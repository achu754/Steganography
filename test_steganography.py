#!/usr/bin/env python3
"""
Test suite for steganography tool
"""

import os
import sys
import numpy as np
from PIL import Image
import tempfile
import shutil
import json
from steganography import (
    SteganographyTool, LSBSteganography, DCTSteganography,
    ImageQualityMetrics, SteganalysisResistance, SteganographyError
)


class TestSteganography:
    """Test suite for steganography functionality"""
    
    def __init__(self):
        self.temp_dir = tempfile.mkdtemp()
        self.tool = SteganographyTool()
        self.create_test_images()
        self.create_test_data()
    
    def __del__(self):
        """Cleanup temporary files"""
        if hasattr(self, 'temp_dir') and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def create_test_images(self):
        """Create test images of various sizes and formats"""
        self.test_images = {}
        
        # Small RGB image
        small_rgb = np.random.randint(0, 256, (64, 64, 3), dtype=np.uint8)
        small_path = os.path.join(self.temp_dir, 'small_rgb.png')
        Image.fromarray(small_rgb).save(small_path)
        self.test_images['small_rgb'] = small_path
        
        # Medium grayscale image
        medium_gray = np.random.randint(0, 256, (256, 256), dtype=np.uint8)
        medium_path = os.path.join(self.temp_dir, 'medium_gray.png')
        Image.fromarray(medium_gray, 'L').save(medium_path)
        self.test_images['medium_gray'] = medium_path
        
        # Large RGB image
        large_rgb = np.random.randint(0, 256, (512, 512, 3), dtype=np.uint8)
        large_path = os.path.join(self.temp_dir, 'large_rgb.png')
        Image.fromarray(large_rgb).save(large_path)
        self.test_images['large_rgb'] = large_path
        
        # Pattern image for better testing
        pattern = np.zeros((128, 128, 3), dtype=np.uint8)
        pattern[:64, :64] = [255, 0, 0]  # Red
        pattern[:64, 64:] = [0, 255, 0]  # Green
        pattern[64:, :64] = [0, 0, 255]  # Blue
        pattern[64:, 64:] = [255, 255, 255]  # White
        pattern_path = os.path.join(self.temp_dir, 'pattern.png')
        Image.fromarray(pattern).save(pattern_path)
        self.test_images['pattern'] = pattern_path
    
    def create_test_data(self):
        """Create test data files"""
        self.test_data = {}
        
        # Small text file
        small_text = "This is a test message for steganography."
        small_path = os.path.join(self.temp_dir, 'small.txt')
        with open(small_path, 'w') as f:
            f.write(small_text)
        self.test_data['small_text'] = small_path
        
        # Medium binary file
        medium_data = os.urandom(1024)  # 1KB random data
        medium_path = os.path.join(self.temp_dir, 'medium.bin')
        with open(medium_path, 'wb') as f:
            f.write(medium_data)
        self.test_data['medium_binary'] = medium_path
        
        # JSON file
        json_data = {
            "name": "test",
            "values": [1, 2, 3, 4, 5],
            "metadata": {"created": "2024", "version": "1.0"}
        }
        json_path = os.path.join(self.temp_dir, 'data.json')
        with open(json_path, 'w') as f:
            json.dump(json_data, f)
        self.test_data['json'] = json_path
    
    def test_lsb_basic(self):
        """Test basic LSB steganography"""
        print("Testing LSB steganography...")
        
        # Test with RGB image
        cover_path = self.test_images['large_rgb']
        data_path = self.test_data['small_text']
        output_path = os.path.join(self.temp_dir, 'stego_lsb.png')
        
        # Hide data
        result = self.tool.hide_file(cover_path, data_path, output_path, 'lsb')
        
        assert os.path.exists(output_path), "Stego image not created"
        assert result['method'] == 'lsb'
        assert result['quality_metrics']['psnr'] > 30, f"PSNR too low: {result['quality_metrics']['psnr']}"
        
        # Extract data
        extract_result = self.tool.extract_file(output_path, self.temp_dir, 'lsb')
        
        # Compare extracted file
        with open(data_path, 'r') as f:
            original = f.read()
        with open(extract_result['output_path'], 'r') as f:
            extracted = f.read()
        
        assert original == extracted, "Extracted data doesn't match original"
        print(f"✓ LSB test passed - PSNR: {result['quality_metrics']['psnr']:.2f} dB")
    
    def test_lsb_with_encryption(self):
        """Test LSB with encryption"""
        print("Testing LSB with encryption...")
        
        cover_path = self.test_images['pattern']
        data_path = self.test_data['json']
        output_path = os.path.join(self.temp_dir, 'stego_lsb_encrypted.png')
        password = "test_password_123"
        
        # Hide encrypted data
        result = self.tool.hide_file(cover_path, data_path, output_path, 'lsb', password=password)
        
        # Extract with correct password
        extract_result = self.tool.extract_file(output_path, self.temp_dir, 'lsb', password=password)
        
        # Verify extracted content
        with open(data_path, 'r') as f:
            original = f.read()
        with open(extract_result['output_path'], 'r') as f:
            extracted = f.read()
        
        assert original == extracted, "Encrypted extraction failed"
        
        # Test with wrong password (should fail)
        try:
            self.tool.extract_file(output_path, self.temp_dir, 'lsb', password="wrong_password")
            assert False, "Should have failed with wrong password"
        except:
            pass  # Expected to fail
        
        print("✓ LSB encryption test passed")
    
    def test_dct_steganography(self):
        """Test DCT steganography"""
        print("Testing DCT steganography...")
        
        cover_path = self.test_images['medium_gray']
        data_path = self.test_data['small_text']
        output_path = os.path.join(self.temp_dir, 'stego_dct.png')
        
        # Hide data
        result = self.tool.hide_file(cover_path, data_path, output_path, 'dct')
        
        assert os.path.exists(output_path), "DCT stego image not created"
        assert result['method'] == 'dct'
        
        # Extract data
        extract_result = self.tool.extract_file(output_path, self.temp_dir, 'dct')
        
        # Compare extracted file
        with open(data_path, 'r') as f:
            original = f.read()
        with open(extract_result['output_path'], 'r') as f:
            extracted = f.read()
        
        assert original == extracted, "DCT extraction failed"
        print(f"✓ DCT test passed - PSNR: {result['quality_metrics']['psnr']:.2f} dB")
    
    def test_capacity_analysis(self):
        """Test capacity analysis"""
        print("Testing capacity analysis...")
        
        # Test LSB capacity
        lsb_result = self.tool.analyze_capacity(self.test_images['large_rgb'], 'lsb', bits_per_channel=1)
        
        expected_capacity = 512 * 512 * 3  # pixels * channels
        assert lsb_result['max_capacity_bits'] == expected_capacity
        assert lsb_result['method'] == 'lsb'
        
        # Test DCT capacity
        dct_result = self.tool.analyze_capacity(self.test_images['medium_gray'], 'dct')
        
        expected_blocks = (256 // 8) * (256 // 8)
        assert dct_result['max_capacity_bits'] == expected_blocks
        
        print("✓ Capacity analysis test passed")
    
    def test_quality_metrics(self):
        """Test image quality metrics"""
        print("Testing quality metrics...")
        
        # Create identical images
        original = np.random.randint(0, 256, (100, 100, 3), dtype=np.uint8)
        identical = original.copy()
        
        # Test identical images
        mse = ImageQualityMetrics.mse(original, identical)
        psnr = ImageQualityMetrics.psnr(original, identical)
        ssim = ImageQualityMetrics.ssim(original, identical)
        
        assert mse == 0, "MSE should be 0 for identical images"
        assert psnr == float('inf'), "PSNR should be infinite for identical images"
        assert abs(ssim - 1.0) < 0.01, "SSIM should be close to 1 for identical images"
        
        # Test different images
        different = original + np.random.randint(-5, 6, original.shape).astype(np.uint8)
        different = np.clip(different, 0, 255)
        
        mse_diff = ImageQualityMetrics.mse(original, different)
        psnr_diff = ImageQualityMetrics.psnr(original, different)
        ssim_diff = ImageQualityMetrics.ssim(original, different)
        
        assert mse_diff > 0, "MSE should be > 0 for different images"
        assert psnr_diff < float('inf'), "PSNR should be finite for different images"
        assert ssim_diff < 1.0, "SSIM should be < 1 for different images"
        
        print("✓ Quality metrics test passed")
    
    def test_steganalysis_resistance(self):
        """Test steganalysis resistance features"""
        print("Testing steganalysis resistance...")
        
        # Create a simple pattern for testing
        pattern = np.tile(np.arange(256, dtype=np.uint8), (256, 1))
        
        # Test chi-square analysis
        chi_square_p = SteganalysisResistance.chi_square_test(pattern)
        assert 0 <= chi_square_p <= 1, "Chi-square p-value should be between 0 and 1"
        
        # Test noise addition
        noisy = SteganalysisResistance.add_noise(pattern, 0.5)
        assert noisy.shape == pattern.shape, "Noisy image shape should match original"
        assert np.any(noisy != pattern), "Noise should change the image"
        
        # Test histogram analysis
        modified = pattern + 1
        modified = np.clip(modified, 0, 255)
        
        hist_analysis = SteganalysisResistance.histogram_analysis(pattern, modified)
        assert 'correlation' in hist_analysis
        assert 'intersection' in hist_analysis
        assert 'chi_square_p' in hist_analysis
        
        print("✓ Steganalysis resistance test passed")
    
    def test_edge_cases(self):
        """Test edge cases and error conditions"""
        print("Testing edge cases...")
        
        # Test with non-existent files
        try:
            self.tool.hide_file('nonexistent.png', 'data.txt', 'output.png')
            assert False, "Should have failed with non-existent cover image"
        except SteganographyError:
            pass
        
        # Test with too much data
        cover_path = self.test_images['small_rgb']  # Small image
        large_data = os.urandom(100000)  # Large data
        large_data_path = os.path.join(self.temp_dir, 'large_data.bin')
        with open(large_data_path, 'wb') as f:
            f.write(large_data)
        
        try:
            output_path = os.path.join(self.temp_dir, 'stego_overflow.png')
            self.tool.hide_file(cover_path, large_data_path, output_path, 'lsb')
            assert False, "Should have failed with too much data"
        except SteganographyError:
            pass
        
        print("✓ Edge cases test passed")
    
    def test_different_bit_depths(self):
        """Test different bit depths for LSB"""
        print("Testing different bit depths...")
        
        cover_path = self.test_images['large_rgb']
        data_path = self.test_data['medium_binary']
        
        for bits in [1, 2, 3, 4]:
            output_path = os.path.join(self.temp_dir, f'stego_bits_{bits}.png')
            
            try:
                result = self.tool.hide_file(
                    cover_path, data_path, output_path, 'lsb',
                    bits_per_channel=bits
                )
                
                # Extract and verify
                extract_result = self.tool.extract_file(
                    output_path, self.temp_dir, 'lsb',
                    bits_per_channel=bits
                )
                
                # Verify file contents
                with open(data_path, 'rb') as f:
                    original = f.read()
                with open(extract_result['output_path'], 'rb') as f:
                    extracted = f.read()
                
                assert original == extracted, f"Failed for {bits} bits per channel"
                print(f"  ✓ {bits} bits/channel - PSNR: {result['quality_metrics']['psnr']:.2f} dB")
                
            except SteganographyError as e:
                if "too large" in str(e).lower():
                    print(f"  ! {bits} bits/channel - Data too large (expected)")
                else:
                    raise
        
        print("✓ Bit depth test passed")
    
    def run_all_tests(self):
        """Run all tests"""
        print("=" * 50)
        print("Running Steganography Tool Tests")
        print("=" * 50)
        
        tests = [
            self.test_lsb_basic,
            self.test_lsb_with_encryption,
            self.test_dct_steganography,
            self.test_capacity_analysis,
            self.test_quality_metrics,
            self.test_steganalysis_resistance,
            self.test_edge_cases,
            self.test_different_bit_depths
        ]
        
        passed = 0
        failed = 0
        
        for test in tests:
            try:
                test()
                passed += 1
            except Exception as e:
                print(f"✗ {test.__name__} failed: {e}")
                failed += 1
        
        print("=" * 50)
        print(f"Tests completed: {passed} passed, {failed} failed")
        print("=" * 50)
        
        if failed == 0:
            print("🎉 All tests passed!")
        else:
            print(f"⚠️  {failed} test(s) failed")
        
        return failed == 0


def create_demo_images():
    """Create demonstration images"""
    print("Creating demo images...")
    
    # Create a sample image with clear patterns
    demo_image = np.zeros((512, 512, 3), dtype=np.uint8)
    
    # Create a gradient pattern
    for i in range(512):
        for j in range(512):
            demo_image[i, j] = [
                int(255 * i / 512),  # Red gradient
                int(255 * j / 512),  # Green gradient
                int(255 * (i + j) / 1024)  # Blue gradient
            ]
    
    demo_path = 'demo_cover.png'
    Image.fromarray(demo_image).save(demo_path)
    print(f"Created demo cover image: {demo_path}")
    
    # Create sample data file
    demo_data = """This is a secret message hidden using steganography!

The message contains:
- Multiple lines of text
- Special characters: !@#$%^&*()
- Numbers: 1234567890
- Unicode: 🔒🗝️💾

This demonstrates the capability of the steganography tool to hide
arbitrary data within image files while maintaining image quality.
"""
    
    data_path = 'demo_secret.txt'
    with open(data_path, 'w', encoding='utf-8') as f:
        f.write(demo_data)
    print(f"Created demo secret file: {data_path}")
    
    return demo_path, data_path


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'demo':
        # Create demo files
        cover_path, data_path = create_demo_images()
        
        print("\nDemo files created. Try these commands:")
        print(f"python steganography.py analyze {cover_path}")
        print(f"python steganography.py hide {cover_path} {data_path} stego_output.png")
        print(f"python steganography.py extract stego_output.png")
        
    else:
        # Run tests
        tester = TestSteganography()
        success = tester.run_all_tests()
        sys.exit(0 if success else 1)