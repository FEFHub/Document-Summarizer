import time
import fitz
import docx
import io
import os
from fpdf import FPDF
from googleapiclient.http import MediaIoBaseDownload
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from dotenv import load_dotenv
from google import genai

load_dotenv()

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']

def authenticate_gdrive():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            from google.auth.transport.requests import Request
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    return build('drive', 'v3', credentials=creds)

def list_files_in_folder(service, folder_id):
    query = f"'{folder_id}' in parents and trashed = false"
    results = service.files().list(q=query, fields="nextPageToken, files(id, name, mimeType, webViewLink)").execute()
    items = results.get('files', [])

    if not items:
        print('No files found in the folder.')
        return []
    else:
        print('Files found:')
        for item in items:
            print(f"- {item['name']} (Type: {item['mimeType']})")
        return items

def download_file(service, file_id, file_name):
    request = service.files().get_media(fileId=file_id)
    with io.FileIO(file_name, 'wb') as fh:
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while done is False:
            status, done = downloader.next_chunk()
            print(f"Downloading {file_name}: {int(status.progress() * 100)}%")
            
    return file_name

def extract_text_from_txt(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()

def extract_text_from_docx(file_path):
    doc = docx.Document(file_path)
    return "\n".join([paragraph.text for paragraph in doc.paragraphs])

def extract_text_from_pdf(file_path):
    text = ""
    with fitz.open(file_path) as pdf:
        for page in pdf:
            text += page.get_text()
    return text

def parse_document(file_path):
    if file_path.endswith('.txt'):
        return extract_text_from_txt(file_path)
    elif file_path.endswith('.docx'):
        return extract_text_from_docx(file_path)
    elif file_path.endswith('.pdf'):
        return extract_text_from_pdf(file_path)
    else:
        return ""

def summarize_text(text, file_name):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    
    prompt = f"You are a strict document summarizer. Read the following text from '{file_name}'. Provide a concise summary that is EXACTLY between 5 and 10 sentences long. Do not use bullet points, output a single paragraph. Text:\n{text}"
    
    response = client.models.generate_content(

        #Put the model name and version in the placeholder below
        model='YOUR-GEMINI-MODEL-NAME',
        contents=prompt
    )
    return response.text

def create_pdf_report(summaries_data, output_filename="AI_Summarization_Report.pdf"):
    print("\nGenerating final PDF report...")
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt="Document Summarization Report", ln=True, align='C')
    pdf.ln(10)
    
    for item in summaries_data:
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 10, txt=f"File: {item['name']}", ln=True)
        if item.get('link'):
            pdf.set_font("Arial", 'U', 10) 
            pdf.set_text_color(0, 0, 255) 
            pdf.cell(0, 10, txt="[Original File Link]", link=item['link'], ln=True)
            pdf.set_text_color(0, 0, 0)
        pdf.set_font("Arial", size=12)
        pdf.multi_cell(0, 10, txt=item['summary'].encode('latin-1', 'replace').decode('latin-1'))
        pdf.ln(5)
    pdf.output(output_filename)
    print(f"Done! Check your folder for {output_filename}")

if __name__ == '__main__':
    service = authenticate_gdrive()
    
    # Replace the string below with your own Google Drive Folder ID to run the program
    FOLDER_ID = 'YOUR-GOOGLE-DRIVE-FOLDER-LINK' 
    
    files = list_files_in_folder(service, FOLDER_ID)
    
    # Data Gathering
    documents_data = []
    print("\n--- PHASE 1: Downloading & Extracting Text ---")
    for item in files:
        name = item['name']
        if name.endswith(('.pdf', '.docx', '.txt')):
            print(f"Processing {name}...")
            downloaded_file_path = download_file(service, item['id'], name)
            extracted_text = parse_document(downloaded_file_path)
            
            if extracted_text.strip():
                documents_data.append({"name": name, "text": extracted_text, "link": item.get('webViewLink', '')})
            else:
                print(f"   -> No readable text found in {name}.")
        else:
             print(f"Skipping {name} (Unsupported format)")

   # AI Summarization & Reporting
    final_summaries = []
    print("\nGenerating AI Summaries")
    
    for doc in documents_data:
        name = doc['name']
        print(f"\nSummarizing {name}...")
        attempts = 0
        max_attempts = 3
        success = False
        
        while attempts < max_attempts and not success:
            try:
                summary = summarize_text(doc['text'], name)
                final_summaries.append({"name": name, "summary": summary, "link": doc['link']})
                print(f"Summary Result")
                print(summary)
                print("----------------------")
                success = True # It worked! Break out of the retry loop.
                
            except Exception as e:
                attempts += 1
                print(f"   -> Attempt {attempts} failed. Error: {e}")
                if attempts < max_attempts:
                    print("   -> Server might be busy. Waiting 10 seconds before retrying...")
                    time.sleep(10)
                else:
                    print("   -> All attempts failed. Skipping document.")
                    final_summaries.append({"name": name, "summary": "Summary failed to generate due to an API error."})
        print("Pausing for 5 seconds to prevent rate limiting...")
        time.sleep(5)
    

    if final_summaries:
        create_pdf_report(final_summaries)
    else:
        print("No summaries were generated to create a report.")