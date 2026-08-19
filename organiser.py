import json
import os
import shutil

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))


def scan_folder(folder_path):
    """Return a list of all filenames in the folder (skip subfolders)."""
    files = [
        f for f in os.listdir(folder_path)
        if os.path.isfile(os.path.join(folder_path, f))
    ]
    print(f"\n  Found {len(files)} files:")
    for filename in files:
        print(f"    - {filename}")
    return files


def categorise_files(filenames):
    """
    Send filenames to GPT, get back a JSON mapping each file to a category.
    Supports nested categories like 'documents/work' or 'images/screenshots'.
    """
    print(f"\n  Asking GPT to categorise {len(filenames)} files...")

    max_tokens = min(4000, max(1000, len(filenames) * 40))

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": """You are a file organisation assistant.
Given a list of filenames, decide which subfolder each file should go into.
Rules:
- Use nested categories where it makes sense, like: images/screenshots, images/photos, documents/work, documents/personal, code/python
- Always put anything work-related (reports, invoices, budgets, presentations) into a folder starting with 'work/'
- Use simple top-level categories for everything else: audio, videos, other
Return ONLY a valid JSON object - no explanation, no markdown, no code blocks:
{"filename.jpg": "images/photos", "notes.txt": "documents/personal", "budget.xlsx": "work/spreadsheets"}"""
                },
                {
                    "role": "user",
                    "content": f"Categorise these files:\n{json.dumps(filenames)}"
                },
            ],
            response_format={"type": "json_object"},
            max_tokens=max_tokens,
        )
    except Exception as exc:
        print(f"  Warning: could not reach OpenAI: {exc}")
        return {}

    choice = response.choices[0]
    raw = (choice.message.content or "").strip()

    if choice.finish_reason == "length":
        print("  Warning: OpenAI response was cut off. Try a smaller folder.")
        return {}

    # Strip markdown code blocks if GPT adds them anyway
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    try:
        categories = json.loads(raw)
        print("  GPT categorised all files successfully")
        return categories
    except json.JSONDecodeError:
        print(f"  Warning: could not parse GPT response:\n{raw}")
        return {}


def save_undo_log(folder_path, categories):
    """
    Before moving anything, save a log of where every file currently is.
    This lets us reverse the operation later.
    """
    undo_log = {}
    for filename, category in categories.items():
        src = os.path.join(folder_path, filename)
        if os.path.exists(src):
            dest = os.path.join(folder_path, category, filename)
            undo_log[dest] = src  # key=where it will be, value=where it was

    log_path = os.path.join(folder_path, "undo_log.json")
    with open(log_path, "w") as file:
        json.dump(undo_log, file, indent=2)

    print(f"\n  Undo log saved to undo_log.json ({len(undo_log)} entries)")
    return log_path


def move_files(folder_path, categories):
    """Create subfolders and move each file into its category folder."""
    print("\n  Moving files...")
    moved = 0

    for filename, category in categories.items():
        src = os.path.join(folder_path, filename)

        if not os.path.exists(src):
            print(f"    Skipping {filename} - not found")
            continue

        # Creates nested folders too, e.g. images/screenshots/
        dest_folder = os.path.join(folder_path, category)
        os.makedirs(dest_folder, exist_ok=True)

        dest = os.path.join(dest_folder, filename)
        shutil.move(src, dest)
        print(f"    {filename}  ->  {category}/")
        moved += 1

    unique_categories = set(categories.values())
    print(f"\n  Moved {moved} files into {len(unique_categories)} categories")


def undo_organisation(folder_path):
    """
    Read undo_log.json and move every file back to its original location.
    """
    log_path = os.path.join(folder_path, "undo_log.json")

    if not os.path.exists(log_path):
        print("\n  No undo_log.json found - nothing to undo.")
        return

    with open(log_path, "r") as file:
        undo_log = json.load(file)

    print(f"\n  Undoing {len(undo_log)} file moves...")
    for dest, src in undo_log.items():
        if os.path.exists(dest):
            os.makedirs(os.path.dirname(src), exist_ok=True)
            shutil.move(dest, src)
            print(f"    Restored: {os.path.basename(src)}")
        else:
            print(f"    Skipping {os.path.basename(dest)} - not found")

    # Clean up empty subfolders
    for item in os.listdir(folder_path):
        item_path = os.path.join(folder_path, item)
        if os.path.isdir(item_path):
            try:
                os.removedirs(item_path)
            except OSError:
                pass

    os.remove(log_path)
    print("\n  Undo complete! All files restored.")


def organise_folder(folder_path):
    print(f"\n{'=' * 55}")
    print("  File Organiser Agent")
    print(f"  Folder: {folder_path}")
    print(f"{'=' * 55}")

    # Check if undo log exists - offer to undo previous run first
    log_path = os.path.join(folder_path, "undo_log.json")
    if os.path.exists(log_path):
        choice = input("\n  A previous organisation exists. Undo it first? (y/n): ").strip().lower()
        if choice == "y":
            undo_organisation(folder_path)
            return

    # Step 1: scan
    filenames = scan_folder(folder_path)
    if not filenames:
        print("  Folder is empty - nothing to organise!")
        return

    # Step 2: categorise with GPT
    categories = categorise_files(filenames)
    if not categories:
        print("  Could not get categories - aborting.")
        return

    # Step 3: show the plan
    print("\n  Here is the plan:")
    for filename, category in categories.items():
        print(f"    {filename}  ->  {category}/")

    # Step 4: confirm before doing anything
    confirm = input("\n  Proceed? (y/n): ").strip().lower()
    if confirm != "y":
        print("  Cancelled - no files were moved.")
        return

    # Step 5: save undo log BEFORE moving anything
    save_undo_log(folder_path, categories)

    # Step 6: move the files
    move_files(folder_path, categories)

    print("\n  Done! Run again on the same folder to undo.")


if __name__ == "__main__":
    folder_path = input("Enter the folder you want to organise: ").strip().strip('"')

    if not os.path.isdir(folder_path):
        print("Folder not found. Please check the path and try again.")
    else:
        organise_folder(folder_path)
