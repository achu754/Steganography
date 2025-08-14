# Advanced Steganography Tool

A comprehensive steganography solution that can hide and extract data within image files using multiple algorithms while maintaining image quality and providing steganalysis resistance features.

## Features

### Core Functionality
- **Multiple Algorithms**: LSB (Least Significant Bit) and DCT (Discrete Cosine Transform) steganography
- **File Hiding**: Hide any type of file within image files
- **Encryption Support**: Password-based encryption using Fernet (AES)
- **Quality Preservation**: Maintains high image quality with PSNR optimization

### Advanced Features
- **Capacity Analysis**: Analyze hiding capacity before embedding
- **Quality Metrics**: MSE, PSNR, and SSIM calculations
- **Steganalysis Resistance**: Chi-square testing and histogram analysis
- **Noise Addition**: Optional noise injection to improve security
- **Multiple Bit Depths**: Configurable bits per channel for LSB

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Make the tool executable:
```bash
chmod +x steganography.py
```

## Usage

### Command Line Interface

#### Analyze Image Capacity
```bash
python steganography.py analyze image.png --method lsb --bits-per-channel 1
```

#### Hide a File
```bash
# Basic hiding
python steganography.py hide cover.png secret.txt output.png --method lsb

# With encryption
python steganography.py hide cover.png secret.txt output.png --method lsb --password mypassword

# With noise for better security
python steganography.py hide cover.png secret.txt output.png --method lsb --add-noise --noise-level 0.2

# Using DCT method
python steganography.py hide cover.png secret.txt output.png --method dct
```

#### Extract a File
```bash
# Basic extraction
python steganography.py extract stego.png --method lsb

# With decryption
python steganography.py extract stego.png --method lsb --password mypassword

# Specify output directory
python steganography.py extract stego.png --output-dir /path/to/output --method lsb
```

### Python API

```python
from steganography import SteganographyTool

tool = SteganographyTool()

# Analyze capacity
capacity = tool.analyze_capacity('cover.png', 'lsb', bits_per_channel=2)
print(f"Max capacity: {capacity['max_capacity_bytes']} bytes")

# Hide file
result = tool.hide_file(
    'cover.png', 
    'secret.txt', 
    'stego.png', 
    method='lsb',
    password='secret123',
    bits_per_channel=1,
    add_noise=True
)
print(f"PSNR: {result['quality_metrics']['psnr']:.2f} dB")

# Extract file
extracted = tool.extract_file('stego.png', method='lsb', password='secret123')
print(f"Extracted: {extracted['filename']}")
```

## Methods

### LSB (Least Significant Bit)
- **Best for**: Large capacity requirements
- **Advantages**: High capacity, simple implementation
- **Parameters**:
  - `bits_per_channel`: Number of LSBs to use (1-8)
  - `add_noise`: Add random noise for security
  - `noise_level`: Noise intensity (0.0-1.0)

### DCT (Discrete Cosine Transform)
- **Best for**: Robustness against compression
- **Advantages**: Resistant to JPEG compression, harder to detect
- **Parameters**:
  - `quality_factor`: Embedding strength (0.1-1.0)
- **Note**: Requires grayscale images or converts RGB to grayscale

## Security Features

### Encryption
- AES encryption via Fernet (cryptography library)
- PBKDF2 key derivation with 100,000 iterations
- Random salt generation for each encryption

### Steganalysis Resistance
- Chi-square statistical testing
- Histogram analysis
- Noise injection options
- Quality metric monitoring

## Quality Metrics

The tool provides comprehensive quality assessment:

- **MSE (Mean Squared Error)**: Lower is better
- **PSNR (Peak Signal-to-Noise Ratio)**: Higher is better (>30 dB recommended)
- **SSIM (Structural Similarity Index)**: Closer to 1.0 is better

## File Format Support

### Supported Input Formats
- PNG (recommended for lossless quality)
- BMP (lossless)
- TIFF (lossless)

### Supported Data Types
- Any file type can be hidden
- Text files, images, binaries, documents
- Preserves original filename and metadata

## Examples

### Example 1: Basic Text Hiding
```bash
# Create sample files
echo "This is a secret message!" > secret.txt
python test_steganography.py demo  # Creates demo_cover.png

# Hide the message
python steganography.py hide demo_cover.png secret.txt stego.png --method lsb

# Analyze the result
python steganography.py analyze stego.png --method lsb

# Extract the message
python steganography.py extract stego.png --method lsb
```

### Example 2: Encrypted Binary Data
```bash
# Hide encrypted binary file
python steganography.py hide cover.png document.pdf stego.png \
    --method lsb --password "secure123" --bits-per-channel 2

# Extract with password
python steganography.py extract stego.png \
    --method lsb --password "secure123" --bits-per-channel 2
```

### Example 3: High-Security Hiding
```bash
# Use DCT with noise for maximum security
python steganography.py hide cover.png sensitive.txt stego.png \
    --method dct --password "topsecret" --add-noise --noise-level 0.1
```

## Performance Guidelines

### Capacity Recommendations
- **LSB 1-bit**: ~12.5% of image size
- **LSB 2-bit**: ~25% of image size  
- **LSB 4-bit**: ~50% of image size
- **DCT**: ~1 bit per 8x8 block

### Quality vs. Capacity Trade-offs
- Higher bits per channel = more capacity but lower quality
- DCT method = lower capacity but better robustness
- Noise addition = better security but slightly lower quality

## Testing

Run the comprehensive test suite:
```bash
# Run all tests
python test_steganography.py

# Create demo files only
python test_steganography.py demo
```

The test suite covers:
- Basic LSB and DCT functionality
- Encryption/decryption
- Quality metrics validation
- Steganalysis resistance
- Edge cases and error handling
- Multiple bit depth configurations

## Error Handling

Common errors and solutions:

- **"Data too large"**: Reduce data size or increase bits per channel
- **"No hidden data found"**: Check method and parameters match hiding process
- **"Invalid encrypted data"**: Verify password and that data was encrypted
- **"Unsupported method"**: Use 'lsb' or 'dct'

## Security Considerations

### Best Practices
1. Use PNG format for best quality preservation
2. Enable encryption for sensitive data
3. Add noise for better steganalysis resistance
4. Keep original and stego images in different locations
5. Use strong passwords (12+ characters)

### Limitations
- LSB method vulnerable to statistical attacks
- DCT requires grayscale conversion
- Large data may significantly impact image quality
- Compression (JPEG) will destroy hidden data

## Technical Details

### Dependencies
- `numpy`: Numerical computations
- `Pillow`: Image processing
- `opencv-python`: Advanced image operations
- `scipy`: DCT transforms and statistical functions
- `cryptography`: Encryption operations
- `scikit-image`: Image quality metrics (optional)

### Architecture
The tool is built with a modular architecture:
- `LSBSteganography`: LSB algorithm implementation
- `DCTSteganography`: DCT algorithm implementation  
- `ImageQualityMetrics`: Quality assessment functions
- `SteganalysisResistance`: Security analysis tools
- `CryptoUtils`: Encryption/decryption utilities
- `SteganographyTool`: Main interface class

## Contributing

This is a defensive security tool designed for:
- Security research and education
- Digital forensics training
- Steganography detection development
- Academic purposes

## License

This tool is provided for educational and defensive security purposes only.# Steganography
