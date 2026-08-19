# AI-Powered Smart File Organiser

A Python automation project that uses an OpenAI language model to intelligently categorise and organise files into suitable folders.

## Features

- Scans files in a selected folder
- Uses AI to categorise files based on their filenames
- Creates suitable folders automatically
- Supports nested categories
- Shows the organisation plan before moving files
- Requires confirmation before making changes
- Creates an undo log
- Allows files to be restored to their original location

## Technologies Used

- Python
- OpenAI API
- JSON
- python-dotenv
- File-system automation

## How It Works

1. The user selects a folder.
2. Python scans the filenames.
3. The filenames are sent to an OpenAI model for categorisation.
4. The model returns structured categories.
5. The proposed organisation is shown to the user.
6. After confirmation, files are moved into suitable folders.
7. An undo log allows the changes to be reversed.

## Motivation

I developed this project to explore how AI can be combined with Python automation to make everyday tasks more intelligent and efficient.

It reflects my growing interest in AI automation, intelligent decision-making and agentic AI systems.

## Security

The OpenAI API key is stored locally in a `.env` file and is excluded from this public repository using `.gitignore`.
