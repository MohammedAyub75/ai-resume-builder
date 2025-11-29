# Use NVIDIA CUDA base image for GPU support
FROM nvidia/cuda:12.8.0-devel-ubuntu22.04
# Avoid interactive prompts during package installation
ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies including Python 3.12 and pip
RUN apt-get update && apt-get install -y \
    software-properties-common \
    wget \
    && add-apt-repository ppa:deadsnakes/ppa \
    && apt-get update \
    && apt-get install -y python3.12 python3.12-venv python3.12-dev \
    && wget https://bootstrap.pypa.io/get-pip.py \
    && python3.12 get-pip.py \
    && rm get-pip.py \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Set Python 3.12 as default
RUN ln -s /usr/bin/python3.12 /usr/bin/python

# Upgrade pip to 25.2
RUN pip install --upgrade pip==25.2

# Set working directory
WORKDIR /app

# Copy requirements file
COPY requirements.txt .

# Install PyTorch with CUDA 12.8 support
RUN pip install torch==2.8.0+cu128 --index-url https://download.pytorch.org/whl/cu128

# Install/upgrade blinker first to avoid distutils uninstall conflict
RUN pip install --ignore-installed --no-cache-dir "blinker>=1.6"

# Install other dependencies
RUN pip install -r requirements.txt

# Copy the application code (assuming project structure at root)
COPY . .

# Expose ports for backend (8000) and frontend (8501)
EXPOSE 8000 8501

# Health check for backend
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run the application (assuming run_app.sh equivalent to run_app.bat; create if needed)
# Note: You'll need to provide or create a run_app.sh script that starts both backend and frontend
CMD ["bash", "-c", "./run_app.sh"]