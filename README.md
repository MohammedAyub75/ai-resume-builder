````markdown
# AI Resume Builder Application Setup

This guide provides instructions on how to run the application locally on a CUDA-enabled GPU system or on Google Colab.

---

## Running using docker

1. **Create a new build using command below**
    ```bash
    docker build -t resume-builder .  
    ```

2. **Run the below command to run the application on windows application**
    ```bash
    docker run --gpus all -p 8000:8000 -p 8501:8501 -v ${PWD}:/app resume-builder  
    ```

---

## Running with Docker Compose

The application can also be run using **docker-compose** for easier setup.  

1. Update your `.env` file (see section below for details).  
2. Start the services:
   ```bash
   docker-compose up --build
````

3. Once running:

   * Backend API → [http://localhost:8000](http://localhost:8000)
   * Frontend (Streamlit) → [http://localhost:8501](http://localhost:8501)

---

## Environment Variables (`.env` file)

The application uses a `.env` file to configure model paths, API keys, and runtime options.

Below are the main variables and their purpose:

| Variable                                                   | Description                                  | Example                             |
| ---------------------------------------------------------- | -------------------------------------------- | ----------------------------------- |
| `MODEL_PATH`                                               | Hugging Face model to load for CV generation | `"google/gemma-3-4b-it"`            |
| `USE_GPU`                                                  | Whether to use GPU (`True` / `False`)        | `True`                              |
| `EMBEDDING_MODEL_NAME`                                     | Embedding model for text processing          | `"BAAI/bge-small-en-v1.5"`          |
| `MAX_NEW_TOKENS`                                           | Max tokens generated for general responses   | `1024`                              |
| `MAX_NEW_TOKENS_ANALYSIS`                                  | Max tokens for analysis tasks                | `256`                               |
| `MAX_NEW_TOKENS_PROFILE_SUMMARY`                           | Profile summary length                       | `150`                               |
| `MAX_NEW_TOKENS_FULL_CV`                                   | Full CV generation limit                     | `128`                               |
| `MAX_NEW_TOKENS_FULL_SECTION`                              | Section-level generation limit               | `256`                               |
| `MAX_NEW_TOKENS_LLAMA`                                     | Token limit for LLaMA model                  | `2048`                              |
| `TEMPERATURE`                                              | Sampling temperature                         | `0.01`                              |
| `TOP_P`                                                    | Top-p nucleus sampling                       | `0.9`                               |
| `MAX_INPUT_LENGTH`                                         | Maximum input length                         | `2048`                              |
| `CHUNK_SIZE` / `CHUNK_OVERLAP`                             | Default chunking for text                    | `600` / `80`                        |
| `CHUNK_SIZE_LLAMAINDEX` / `CHUNK_OVERLAP_LLAMAINDEX`       | Chunking for LlamaIndex                      | `1024` / `200`                      |
| `CHUNK_SIZE_TEXT_SPLITTER` / `CHUNK_OVERLAP_TEXT_SPLITTER` | Chunking for TextSplitter                    | `1000` / `200`                      |
| `QUANTIZATION`                                             | Model quantization type                      | `"4bit"`                            |
| `API_HOST`                                                 | API host binding                             | `"0.0.0.0"`                         |
| `API_PORT`                                                 | API port                                     | `8000`                              |
| `DEBUG`                                                    | Debug mode (`True` / `False`)                | `True`                              |
| `LANGSMITH_TRACING`                                        | Enable LangSmith tracing (`True` / `False`)  | `False`                             |
| `LANGSMITH_API_KEY`                                        | API key for LangSmith                        | `your_langsmith_key`                |
| `LANGSMITH_PROJECT`                                        | Project name in LangSmith                    | `cv-builder`                        |
| `LANGSMITH_ENDPOINT`                                       | LangSmith API endpoint                       | `"https://api.smith.langchain.com"` |
| `HF_TOKEN`                                                 | Hugging Face token (required to pull models) | `your_hf_token_here`                |

⚠️ **Important:** Never commit your `.env` file with real API keys or tokens to a public repository.

---

## Running Locally

Follow these instructions to run the application on your local machine.

### Prerequisites

Ensure you have the following installed on your system:

* Python version: 3.12.9
* pip version: 25.2
* CUDA version: 12.8
* A GPU-enabled system with CUDA enabled.

### Installation and Setup

1. **Create and activate a virtual environment:**

   ```bash
   python -m venv venv
   ```

   On a Windows machine, activate it using:

   ```bash
   .\venv\Scripts\activate
   ```

2. **Install the GPU-enabled version of PyTorch:**

   ```bash
   pip install torch==2.8.0+cu128 --index-url https://download.pytorch.org/whl/cu128
   ```

3. **Install other required packages:**

   ```bash
   pip install -r requirements.txt
   ```

4. **Verify GPU and Torch Installation:**
   Run the following command to ensure PyTorch is installed and can access the GPU.

   ```bash
   python -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0))"
   ```

### Running the Application

1. **Launch the application (Windows):**

   ```bash
   .\run_app.bat
   ```

   This command will start both the backend AI service and the frontend Streamlit application.

2. **Access the Frontend:**
   Open a web browser and navigate to `http://localhost:8501` to use the Streamlit app.

3. **Test the Backend:**
   You can test the backend by navigating to `http://localhost:8000/health`. It should return the following JSON response:

   ```json
   {"status": "healthy", "gpu_available": true}
   ```

---

## Running on Google Colab

Alternatively, you can run the application using Google Colab.

### Prerequisites

* Use the `resumebuilder.ipynb` file.
* Ensure your Colab session is connected to a T4 GPU runtime.
* A Hugging Face token. You can get one from [Hugging Face Tokens](https://huggingface.co/settings/tokens).
* An ngrok token. You can get one from [ngrok Tokens](https://dashboard.ngrok.com/get-started/your-authtoken).

### Setup

In cell number 2 of the `resumebuilder.ipynb` notebook, provide your Hugging Face and ngrok tokens as shown below:

```python
import os

# Set environment variables
# To get hugging face token visit link: https://huggingface.co/settings/tokens
os.environ["HF_TOKEN"] = "your hugging face token here"
os.environ["USE_GPU"] = "true"

# To get your ngrok token visit link: https://dashboard.ngrok.com/get-started/your-authtoken
# Set ngrok auth token
!ngrok authtoken "ngrok token here"
```

---

## Using the Application

Once the app is running, open a web browser and navigate to `http://localhost:8501` (or the ngrok URL if on Colab).
The app title is **"Resume Generator and Editor."** Follow these steps:

### Step 1: Choose Input Method and Upload Your Resume

* In the sidebar on the left, under **"Input Options,"** select:

  * **Upload Files** (recommended for file-based resumes)
  * or **Paste Text** (enter resume/job description manually).
* **Upload your resume file**:
  Click **"Upload Resume (PDF/DOCX)"** and select a `.pdf` or `.docx` file.
* **Optionally, upload a job description**:
  Click **"Upload Job Description (PDF/DOCX, optional)"** to tailor the resume with ATS optimization.

Then click the **"Generate Resume"** button.
The app sends the files to the backend API (`/upload-generate-cv-enhanced`). Processing may take a few minutes. Errors (e.g., invalid format) will display a message.

---

### Step 2: View the Generated Enhanced Resume

After processing, go to the **"Resume Chat"** section.
You’ll see a formatted resume with sections like:

* Name
* Contact (phone, email, location, LinkedIn)
* Profile Summary
* Education (degree, institution, year, GPA)
* Experience (title, company, duration, location, description)
* Skills (comma-separated list)
* Achievements (bullet points)
* Projects (name, description, technologies)

If a job description was provided, **ATS Feedback** will also be shown, including:

* ATS Score
* Missing Keywords
* Suggested Improvements
* Keyword Matches (JSON format)
* Overall Feedback

---

### Step 3: Edit the Resume Using Natural Language Instructions

In **"Resume Chat"**, at the bottom:

* Enter instructions like:

  * "Add Docker and Kubernetes to skills"
  * "Update the profile summary to emphasize leadership experience"
  * "Remove the GPA from education"
  * "Add a new project: AI Chatbot - Built using Streamlit and FastAPI"
* Press **Enter** or click **Send**.

The backend (`/update-resume-enhanced`) processes the update and returns a new version.
You’ll see **"Updated Resume:"** and, if applicable, **"Updated ATS Feedback:"**.
Repeat as many times as needed. The chat keeps a history of versions.

> 💡 Be specific in instructions for accurate changes. If the job description changes, regenerate from scratch.

---

### Step 4: Download the Enhanced or Edited Resume

* Scroll to **"Download Resume"**.
* Choose format:

  * **docx** (editable in Word/Google Docs/LibreOffice)
  * **pdf** (for sharing/printing)
* Click **Download**.

The backend (`/download-resume`) generates the file (e.g., `resume_John_Doe.docx`).
Save it locally and open in external tools for further manual edits.

If you edit again in chat, re-download the latest version.

---

## Additional Tips and Troubleshooting

* **Editing in Various Formats**:

  * DOCX → Microsoft Word, Google Docs, LibreOffice.
  * PDF → Adobe Acrobat, Smallpdf, or convert to DOCX.

* **Session Persistence**: Data is stored in browser session. Refreshing/closing will reset.

* **Job Description Impact**: Always include one for ATS optimizations.

* **Logging & Errors**: Check terminal/console logs where app is running.

* **Limitations**: Only PDF/DOCX inputs supported. Outputs only DOCX/PDF.

* **Testing**: Verify backend health via `http://localhost:8000/health`.

```

---

Do you also want me to **annotate your actual `docker-compose.yml`** with inline comments showing where each `.env` variable is used? That would make the link between README and compose config crystal clear.
```
