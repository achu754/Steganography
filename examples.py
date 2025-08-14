#!/usr/bin/env python3
"""
Examples demonstrating steganography tool usage
"""

import os
import numpy as np
from PIL import Image
from steganography import SteganographyTool
import json


def create_sample_data():
    """Create sample images and data for demonstrations"""
    print("Creating sample data...")
    
    # Create a colorful test image
    width, height = 512, 384
    image = np.zeros((height, width, 3), dtype=np.uint8)
    
    # Create a landscape-like pattern
    # Sky gradient (blue to light blue)
    for y in range(height // 3):
        intensity = int(100 + (155 * y) / (height // 3))
        image[y, :] = [135, 206, intensity]  # Sky blue gradient
    
    # Mountains (dark gray to light gray)
    mountain_height = height // 6
    for y in range(height // 3, height // 3 + mountain_height):
        for x in range(width):
            # Create mountain peaks
            peak = int(mountain_height * 0.7 * np.sin(x * 0.02) + mountain_height * 0.3)
            if y - height // 3 < peak:
                intensity = int(60 + 40 * (mountain_height - (y - height // 3)) / mountain_height)
                image[y, x] = [intensity, intensity, intensity]
    
    # Ground (green to brown gradient)
    ground_start = height // 3 + mountain_height
    for y in range(ground_start, height):
        green_intensity = int(100 - 50 * (y - ground_start) / (height - ground_start))
        image[y, :] = [139, green_intensity + 69, 19]  # Brown-green gradient
    
    # Add some texture
    for y in range(height):
        for x in range(width):
            noise = np.random.randint(-10, 11, 3)
            image[y, x] = np.clip(image[y, x] + noise, 0, 255)
    
    Image.fromarray(image).save('sample_landscape.png')
    
    # Create a geometric pattern image
    pattern = np.zeros((256, 256, 3), dtype=np.uint8)
    
    # Create checkerboard pattern with colors
    square_size = 32
    colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]
    
    for y in range(0, 256, square_size):
        for x in range(0, 256, square_size):
            color_idx = ((y // square_size) + (x // square_size)) % len(colors)
            pattern[y:y+square_size, x:x+square_size] = colors[color_idx]
    
    Image.fromarray(pattern).save('sample_pattern.png')
    
    # Create grayscale image for DCT testing
    gray_image = np.zeros((320, 320), dtype=np.uint8)
    
    # Create spiral pattern
    center_x, center_y = 160, 160
    for y in range(320):
        for x in range(320):
            dx, dy = x - center_x, y - center_y
            distance = np.sqrt(dx*dx + dy*dy)
            angle = np.arctan2(dy, dx)
            intensity = int(128 + 100 * np.sin(distance * 0.1 + angle * 3))
            gray_image[y, x] = np.clip(intensity, 0, 255)
    
    Image.fromarray(gray_image, 'L').save('sample_grayscale.png')
    
    # Create sample text files
    with open('sample_message.txt', 'w') as f:
        f.write("""Secret Message for Steganography Demo

This message demonstrates the capability to hide text data within images.

The message contains:
• Multiple paragraphs
• Special characters: !@#$%^&*()
• Numbers: 1234567890
• Unicode symbols: 🔒 🗝️ 💾 🖼️

This text will be completely invisible when hidden in the cover image,
yet perfectly recoverable when extracted using the correct method and parameters.

--- End of Secret Message ---""")
    
    # Create sample JSON data
    json_data = {
        "secret_data": {
            "user": "agent_007",
            "mission": "Operation Steganography",
            "coordinates": [40.7128, -74.0060],
            "classified": True,
            "access_codes": ["alpha", "bravo", "charlie"],
            "timestamp": "2024-01-15T10:30:00Z"
        },
        "metadata": {
            "encryption_level": "AES-256",
            "steganography_method": "LSB",
            "cover_type": "image"
        }
    }
    
    with open('sample_data.json', 'w') as f:
        json.dump(json_data, f, indent=2)
    
    # Create binary data file
    binary_data = bytearray()
    for i in range(1000):
        binary_data.extend([(i * 7) % 256, (i * 13) % 256, (i * 19) % 256])
    
    with open('sample_binary.dat', 'wb') as f:
        f.write(binary_data)
    
    print("Sample data created:")
    print("  - sample_landscape.png (color landscape image)")
    print("  - sample_pattern.png (geometric pattern)")
    print("  - sample_grayscale.png (spiral pattern)")
    print("  - sample_message.txt (text message)")
    print("  - sample_data.json (JSON data)")
    print("  - sample_binary.dat (binary data)")


def example_basic_lsb():
    """Example 1: Basic LSB steganography"""
    print("\n" + "="*60)
    print("EXAMPLE 1: Basic LSB Steganography")
    print("="*60)
    
    tool = SteganographyTool()
    
    # Analyze capacity first
    print("\n1. Analyzing image capacity...")
    capacity = tool.analyze_capacity('sample_landscape.png', 'lsb', bits_per_channel=1)
    print(f"   Image size: {capacity['image_size']}")
    print(f"   Max capacity: {capacity['max_capacity_bytes']:,} bytes")
    
    # Hide message
    print("\n2. Hiding secret message...")
    result = tool.hide_file(
        'sample_landscape.png',
        'sample_message.txt', 
        'stego_basic.png',
        method='lsb',
        bits_per_channel=1
    )
    
    print(f"   Data hidden successfully!")
    print(f"   PSNR: {result['quality_metrics']['psnr']:.2f} dB")
    print(f"   SSIM: {result['quality_metrics']['ssim']:.4f}")
    print(f"   Chi-square p-value: {result['steganalysis']['chi_square_p']:.6f}")
    
    # Extract message
    print("\n3. Extracting hidden message...")
    extracted = tool.extract_file('stego_basic.png', method='lsb', bits_per_channel=1)
    
    print(f"   Message extracted to: {extracted['output_path']}")
    print(f"   File size: {extracted['size']} bytes")
    
    # Verify content
    with open('sample_message.txt', 'r') as f:
        original = f.read()
    with open(extracted['output_path'], 'r') as f:
        recovered = f.read()
    
    print(f"   Content match: {'✓' if original == recovered else '✗'}")


def example_encrypted_hiding():
    """Example 2: Encrypted file hiding"""
    print("\n" + "="*60)
    print("EXAMPLE 2: Encrypted File Hiding")
    print("="*60)
    
    tool = SteganographyTool()
    password = "SecurePassword123!"
    
    print("\n1. Hiding encrypted JSON data...")
    result = tool.hide_file(
        'sample_pattern.png',
        'sample_data.json',
        'stego_encrypted.png',
        method='lsb',
        password=password,
        bits_per_channel=2  # Use 2 bits for more capacity
    )
    
    print(f"   Encrypted data hidden successfully!")
    print(f"   PSNR: {result['quality_metrics']['psnr']:.2f} dB")
    print(f"   Data size: {result['data_size']} bytes")
    
    print("\n2. Extracting with correct password...")
    extracted = tool.extract_file(
        'stego_encrypted.png',
        method='lsb',
        password=password,
        bits_per_channel=2
    )
    
    print(f"   Decrypted file: {extracted['filename']}")
    
    # Verify JSON content
    with open('sample_data.json', 'r') as f:
        original_data = json.load(f)
    with open(extracted['output_path'], 'r') as f:
        recovered_data = json.load(f)
    
    print(f"   JSON integrity: {'✓' if original_data == recovered_data else '✗'}")
    
    print("\n3. Testing wrong password (should fail)...")
    try:
        tool.extract_file(
            'stego_encrypted.png',
            method='lsb',
            password="WrongPassword",
            bits_per_channel=2
        )
        print("   ✗ ERROR: Should have failed!")
    except Exception:
        print("   ✓ Correctly rejected wrong password")


def example_dct_steganography():
    """Example 3: DCT-based steganography"""
    print("\n" + "="*60)
    print("EXAMPLE 3: DCT Steganography (Robust)")
    print("="*60)
    
    tool = SteganographyTool()
    
    print("\n1. Analyzing DCT capacity...")
    capacity = tool.analyze_capacity('sample_grayscale.png', 'dct')
    print(f"   Max DCT capacity: {capacity['max_capacity_bytes']} bytes")
    
    print("\n2. Hiding data using DCT method...")
    result = tool.hide_file(
        'sample_grayscale.png',
        'sample_message.txt',
        'stego_dct.png',
        method='dct',
        quality_factor=0.2
    )
    
    print(f"   DCT hiding completed!")
    print(f"   PSNR: {result['quality_metrics']['psnr']:.2f} dB")
    print(f"   Method: {result['method']}")
    
    print("\n3. Extracting DCT-hidden data...")
    extracted = tool.extract_file('stego_dct.png', method='dct')
    
    print(f"   Extracted file: {extracted['filename']}")
    
    # Verify content
    with open('sample_message.txt', 'r') as f:
        original = f.read()
    with open(extracted['output_path'], 'r') as f:
        recovered = f.read()
    
    print(f"   Content verification: {'✓' if original == recovered else '✗'}")


def example_high_capacity():
    """Example 4: High-capacity hiding with quality analysis"""
    print("\n" + "="*60)
    print("EXAMPLE 4: High-Capacity Hiding")
    print("="*60)
    
    tool = SteganographyTool()
    
    print("\n1. Testing different bit depths...")
    cover_image = 'sample_landscape.png'
    data_file = 'sample_binary.dat'
    
    for bits in [1, 2, 3, 4]:
        try:
            output_file = f'stego_{bits}bit.png'
            
            print(f"\n   Testing {bits} bits per channel:")
            
            result = tool.hide_file(
                cover_image,
                data_file,
                output_file,
                method='lsb',
                bits_per_channel=bits
            )
            
            print(f"     ✓ Success - PSNR: {result['quality_metrics']['psnr']:.2f} dB")
            print(f"     Data size: {result['data_size']} bytes")
            print(f"     SSIM: {result['quality_metrics']['ssim']:.4f}")
            
            # Quick extraction test
            extracted = tool.extract_file(output_file, method='lsb', bits_per_channel=bits)
            print(f"     ✓ Extraction successful: {extracted['size']} bytes")
            
        except Exception as e:
            print(f"     ✗ Failed: {str(e)}")


def example_steganalysis_resistance():
    """Example 5: Steganalysis resistance features"""
    print("\n" + "="*60)
    print("EXAMPLE 5: Steganalysis Resistance")
    print("="*60)
    
    tool = SteganographyTool()
    
    print("\n1. Hiding with noise addition for better security...")
    result = tool.hide_file(
        'sample_pattern.png',
        'sample_message.txt',
        'stego_secure.png',
        method='lsb',
        bits_per_channel=1,
        add_noise=True,
        noise_level=0.2
    )
    
    print(f"   Secure hiding completed!")
    print(f"   PSNR: {result['quality_metrics']['psnr']:.2f} dB")
    print(f"   Chi-square p-value: {result['steganalysis']['chi_square_p']:.6f}")
    print(f"   Histogram correlation: {result['steganalysis']['correlation']:.6f}")
    
    print("\n2. Comparing with standard hiding (no noise)...")
    result_standard = tool.hide_file(
        'sample_pattern.png',
        'sample_message.txt',
        'stego_standard.png',
        method='lsb',
        bits_per_channel=1,
        add_noise=False
    )
    
    print(f"   Standard hiding:")
    print(f"   Chi-square p-value: {result_standard['steganalysis']['chi_square_p']:.6f}")
    print(f"   Histogram correlation: {result_standard['steganalysis']['correlation']:.6f}")
    
    print("\n3. Security analysis:")
    if result['steganalysis']['chi_square_p'] > result_standard['steganalysis']['chi_square_p']:
        print("   ✓ Noise addition improved steganalysis resistance")
    else:
        print("   ~ Noise effect varies with image content")
    
    # Test extraction
    extracted = tool.extract_file('stego_secure.png', method='lsb', bits_per_channel=1)
    print(f"   ✓ Secure extraction successful: {extracted['filename']}")


def example_api_usage():
    """Example 6: Direct API usage"""
    print("\n" + "="*60)
    print("EXAMPLE 6: Direct API Usage")
    print("="*60)
    
    from steganography import LSBSteganography, ImageQualityMetrics
    import numpy as np
    
    print("\n1. Using LSB class directly...")
    
    # Load image
    image = Image.open('sample_landscape.png')
    image_array = np.array(image)
    
    # Prepare data
    secret_text = "Direct API usage example!"
    secret_bytes = secret_text.encode('utf-8')
    
    # Hide data directly
    stego_array = LSBSteganography.hide_data(image_array, secret_bytes, bits_per_channel=2)
    
    # Calculate quality metrics
    mse = ImageQualityMetrics.mse(image_array, stego_array)
    psnr = ImageQualityMetrics.psnr(image_array, stego_array)
    ssim = ImageQualityMetrics.ssim(image_array, stego_array)
    
    print(f"   Direct embedding completed")
    print(f"   MSE: {mse:.4f}")
    print(f"   PSNR: {psnr:.2f} dB") 
    print(f"   SSIM: {ssim:.4f}")
    
    # Extract data directly
    extracted_bytes = LSBSteganography.extract_data(stego_array, bits_per_channel=2)
    extracted_text = extracted_bytes.decode('utf-8')
    
    print(f"   Extracted text: '{extracted_text}'")
    print(f"   Match: {'✓' if secret_text == extracted_text else '✗'}")
    
    # Save result
    stego_image = Image.fromarray(stego_array)
    stego_image.save('stego_api_direct.png')
    print(f"   Saved: stego_api_direct.png")


def run_all_examples():
    """Run all examples"""
    print("Advanced Steganography Tool - Examples")
    print("=" * 80)
    
    # Create sample data
    create_sample_data()
    
    # Run examples
    examples = [
        example_basic_lsb,
        example_encrypted_hiding, 
        example_dct_steganography,
        example_high_capacity,
        example_steganalysis_resistance,
        example_api_usage
    ]
    
    for i, example in enumerate(examples, 1):
        try:
            example()
        except Exception as e:
            print(f"\nExample {i} failed: {e}")
    
    print("\n" + "="*80)
    print("Examples completed! Check the generated stego_*.png files.")
    print("Generated files:")
    for filename in os.listdir('.'):
        if filename.startswith('stego_') or filename.startswith('sample_'):
            size = os.path.getsize(filename)
            print(f"  - {filename} ({size:,} bytes)")
    print("="*80)


if __name__ == '__main__':
    run_all_examples()