import os
import re
import tempfile
from fastapi import UploadFile
import pdfplumber
import docx
import PyPDF2
import requests
from bs4 import BeautifulSoup


class FileProcessor:
    """
    A utility class for processing and extracting text from various file formats.
    Supports PDF, DOCX, TXT files and web URLs with caching capabilities.
    """

    def __init__(self):
        """
        Initialize the FileProcessor with an empty document cache.
        The cache stores previously processed documents to avoid redundant processing.
        """
        print("Entering FileProcessor.__init__")
        self.document_cache = {}
        print("Exiting FileProcessor.__init__")

    def extract_text_from_upload(self, file: UploadFile) -> str:
        """
        Extract text content from an uploaded file (FastAPI UploadFile).
        Creates a temporary file and processes it based on its extension.

        Args:
            file (UploadFile): The uploaded file object from FastAPI

        Returns:
            str: Extracted text content from the file

        Raises:
            ValueError: If the file format is not supported
        """
        print("Entering FileProcessor.extract_text_from_upload")
        # Create a temporary file
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=os.path.splitext(file.filename)[1]
        ) as temp_file:
            content = file.file.read()
            temp_file.write(content)
            temp_path = temp_file.name

        try:
            # Extract text based on file extension
            if file.filename.lower().endswith(".pdf"):
                text = self.extract_text_from_pdf(temp_path)
            elif file.filename.lower().endswith(".docx"):
                text = self.extract_text_from_docx(temp_path)
            else:
                raise ValueError(f"Unsupported file format: {file.filename}")

            print("Exiting FileProcessor.extract_text_from_upload (success)")
            return text
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_path)
            except:
                pass  # Ignore cleanup errors

    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """
        Extract text content from a PDF file using multiple PDF libraries for reliability.
        Tries pdfplumber first, falls back to PyPDF2 if needed. Results are cached.

        Args:
            pdf_path (str): Path to the PDF file

        Returns:
            str: Extracted text content from the PDF

        Raises:
            Exception: If both PDF extraction methods fail
        """
        print("Entering FileProcessor.extract_text_from_pdf")
        if pdf_path in self.document_cache:
            print("Exiting FileProcessor.extract_text_from_pdf (cached)")
            return self.document_cache[pdf_path]

        text = ""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    text += page.extract_text() + "\n"
        except Exception as e:
            print(f"Error with pdfplumber: {e}")
            try:
                with open(pdf_path, "rb") as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    for page in pdf_reader.pages:
                        text += page.extract_text() + "\n"
            except Exception as e2:
                print(f"Error with PyPDF2: {e2}")
                print("Exiting FileProcessor.extract_text_from_pdf (error)")
                raise Exception(f"Failed to extract text from PDF: {e2}")

        self.document_cache[pdf_path] = text
        print("Exiting FileProcessor.extract_text_from_pdf")
        return text

    def extract_text_from_docx(self, docx_path: str) -> str:
        """
        Extract text content from a DOCX file, including both paragraphs and tables.
        Processes all document elements and caches the results.

        Args:
            docx_path (str): Path to the DOCX file

        Returns:
            str: Extracted text content from the document

        Raises:
            Exception: If DOCX extraction fails
        """
        print("Entering FileProcessor.extract_text_from_docx")
        if docx_path in self.document_cache:
            print("Exiting FileProcessor.extract_text_from_docx (cached)")
            return self.document_cache[docx_path]

        text = ""
        try:
            doc = docx.Document(docx_path)
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"

            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + "\n"
        except Exception as e:
            print(f"Error extracting from DOCX: {e}")
            print("Exiting FileProcessor.extract_text_from_docx (error)")
            raise Exception(f"Failed to extract text from DOCX: {e}")

        self.document_cache[docx_path] = text
        print("Exiting FileProcessor.extract_text_from_docx")
        return text

    def extract_text_from_url(self, url: str) -> str:
        """
        Extract text content from a web page URL, focusing on main content areas.
        Removes scripts, styles, and navigation elements while attempting to identify
        and extract the primary content section.

        Args:
            url (str): Web page URL to extract text from

        Returns:
            str: Extracted and cleaned text content from the webpage
                Returns empty string if extraction fails

        Features:
            - Uses custom User-Agent to avoid blocks
            - Removes non-content elements (scripts, styles, nav)
            - Attempts to identify main content area
            - Cleans and formats extracted text
            - Caches results for repeated requests
        """
        print("Entering FileProcessor.extract_text_from_url")
        if url in self.document_cache:
            print("Exiting FileProcessor.extract_text_from_url (cached)")
            return self.document_cache[url]

        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            response = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, "html.parser")

            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()

            main_content = (
                soup.find("main")
                or soup.find("article")
                or soup.find("div", class_=re.compile(r"content|main|body", re.I))
            )

            if main_content:
                text = main_content.get_text()
            else:
                text = soup.get_text()

            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split(" "))
            text = "\n".join(chunk for chunk in chunks if chunk)

            self.document_cache[url] = text
            print("Exiting FileProcessor.extract_text_from_url")
            return text

        except Exception as e:
            print(f"Error extracting from URL: {e}")
            print("Exiting FileProcessor.extract_text_from_url (error)")
            return ""

    def extract_text_from_file(self, file_path: str) -> str:
        """
        Extract text content from a file based on its extension.
        Acts as a dispatcher to appropriate extraction method based on file type.
        Supports PDF, DOCX, and TXT files with caching.

        Args:
            file_path (str): Path to the file to process

        Returns:
            str: Extracted text content from the file

        Raises:
            ValueError: If the file format is not supported

        Supported formats:
            - PDF (.pdf): Uses extract_text_from_pdf
            - Word (.docx): Uses extract_text_from_docx
            - Text (.txt): Direct reading with UTF-8 encoding
        """
        print("Entering FileProcessor.extract_text_from_file")
        if file_path in self.document_cache:
            print("Exiting FileProcessor.extract_text_from_file (cached)")
            return self.document_cache[file_path]

        if file_path.endswith(".pdf"):
            text = self.extract_text_from_pdf(file_path)
        elif file_path.endswith(".docx"):
            text = self.extract_text_from_docx(file_path)
        elif file_path.endswith(".txt"):
            with open(file_path, "r", encoding="utf-8") as file:
                text = file.read()
        else:
            print("Exiting FileProcessor.extract_text_from_file (unsupported format)")
            raise ValueError(f"Unsupported file format: {file_path}")

        self.document_cache[file_path] = text
        print("Exiting FileProcessor.extract_text_from_file")
        return text
