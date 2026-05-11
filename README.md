# Document Summarizer via Google Drive Integration

This is a Python application that connects to a Google Drive folder, downloads documents (PDF, DOCX, TXT), extracts their text, and generates summaries using the Google Gemini AI model. The final output is saved as a formatted PDF report.

## Setup Instructions

### 1. Clone the Repository
Download or clone this repository to your local machine.

### 2. Install Dependencies
Open your terminal in the project folder and run:
`pip install -r requirements.txt`

### 3. Setup Google Drive Credentials
1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Enable the **Google Drive API**.
3. Create an **OAuth Client ID** (Desktop App).
4. Download the JSON file, rename it exactly to `credentials.json`, and place it in the root folder of this project.

### 4. Setup Gemini API Key
1. Get a free API key from [Google AI Studio](https://aistudio.google.com/).
2. Rename the `.env.example` file to `.env`.
3. Open the `.env` file and paste your API key inside.
4. Open `main.py` and replace the `model` variable with the model that best fit your purpose and subscription plan.
5. If you are not sure which models are available in your subcription plan then run `check_models.py` in terminal with the following command `python check_models.py`

### 5. Configure the Target Folder
1. Create a folder in your Google Drive and upload some test files (.pdf, .docx, .txt).
2. Get the Folder ID from the URL (the long string of characters).
3. Open `main.py` and replace the `FOLDER_ID` variable at the bottom with your new ID.

### 6. Run the Application
Run the script using:
`python main.py`

A browser window will open asking you to authenticate with Google Drive. Once authorized, the script will process the files and generate an `AI_Summarization_Report.pdf` in your directory.