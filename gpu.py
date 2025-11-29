import torch


"""
GPU management module for optimizing PyTorch operations.
Provides functionality to detect, monitor, and manage GPU resources.
"""


def check_gpu() -> bool:
    """
    Check for GPU availability and display basic information.

    Returns:
        bool: True if a CUDA-capable GPU is available, False otherwise

    Output:
        Prints GPU name and count if available, or CPU usage warning if not
    """
    if torch.cuda.is_available():
        gpu_count = torch.cuda.device_count()
        gpu_name = torch.cuda.get_device_name(0)
        print(f"🎯 GPU detected: {gpu_name} (Count: {gpu_count})")
        return True
    else:
        print("⚠️ No GPU detected. Using CPU (slower)")
        return False


def optimize_gpu_memory() -> None:
    """
    Clear unused GPU memory cache to optimize memory usage.
    This function helps prevent out-of-memory errors by freeing up
    cached tensors and memory fragments that are no longer needed.

    Effects:
        - Calls torch.cuda.empty_cache() if GPU is available
        - Prints confirmation message after clearing
        - No effect if GPU is not available
    """
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        print("🧹 GPU memory cleared")


def get_gpu_info() -> None:
    """
    Display detailed information about the primary GPU device.
    Provides comprehensive information about GPU capabilities and specifications.

    Output information:
        - GPU Name/Model
        - Total GPU Memory in GB
        - Number of CUDA cores/processors

    Note:
        Prints 'No GPU available' message if no CUDA device is detected
    """
    if torch.cuda.is_available():
        device = torch.cuda.get_device_properties(0)
        print(f"GPU Name: {torch.cuda.get_device_name(0)}")
        print(f"GPU Memory: {device.total_memory / 1024**3:.1f} GB")
        print(f"GPU Cores: {device.multi_processor_count}")
    else:
        print("No GPU available")
