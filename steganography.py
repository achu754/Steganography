#!/usr/bin/env python3
"""
Advanced Steganography Tool
Supports multiple hiding algorithms with steganalysis resistance
"""

import os
import sys
import numpy as np
from PIL import Image
import cv2
from scipy import fftpack
from scipy.stats import chi2
import hashlib
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import json
import argparse
from typing import Tuple, Optional, Dict, Any
import warnings
warnings.filterwarnings('ignore')


class SteganographyError(Exception):
    """Custom exception for steganography operations"""
    pass


class ImageQualityMetrics:
    """Calculate image quality metrics for steganography analysis"""
    
    @staticmethod
    def mse(original: np.ndarray, modified: np.ndarray) -> float:
        """Calculate Mean Squared Error"""
        return np.mean((original - modified) ** 2)
    
    @staticmethod
    def psnr(original: np.ndarray, modified: np.ndarray) -> float:
        """Calculate Peak Signal-to-Noise Ratio"""
        mse_val = ImageQualityMetrics.mse(original, modified)
        if mse_val == 0:
            return float('inf')
        max_pixel = 255.0
        return 20 * np.log10(max_pixel / np.sqrt(mse_val))
    
    @staticmethod
    def ssim(original: np.ndarray, modified: np.ndarray) -> float:
        """Calculate Structural Similarity Index"""
        try:
            from skimage.metrics import structural_similarity as ssim
            if len(original.shape) == 3:
                return ssim(original, modified, multichannel=True, channel_axis=2)
            return ssim(original, modified)
        except ImportError:
            # Fallback simple SSIM calculation
            c1, c2 = 0.01**2, 0.03**2
            mu1, mu2 = original.mean(), modified.mean()
            sigma1_sq = original.var()
            sigma2_sq = modified.var()
            sigma12 = np.mean((original - mu1) * (modified - mu2))
            
            numerator = (2 * mu1 * mu2 + c1) * (2 * sigma12 + c2)
            denominator = (mu1**2 + mu2**2 + c1) * (sigma1_sq + sigma2_sq + c2)
            return numerator / denominator


class LSBSteganography:
    """Least Significant Bit steganography implementation"""
    
    @staticmethod
    def hide_data(image_array: np.ndarray, data: bytes, bits_per_channel: int = 1) -> np.ndarray:
        """Hide data using LSB technique"""
        if bits_per_channel < 1 or bits_per_channel > 8:
            raise SteganographyError("bits_per_channel must be between 1 and 8")
        
        # Convert data to binary
        binary_data = ''.join(format(byte, '08b') for byte in data)
        binary_data += '1111111111111110'  # End marker
        
        # Calculate capacity
        total_pixels = image_array.size
        max_bits = total_pixels * bits_per_channel
        
        if len(binary_data) > max_bits:
            raise SteganographyError(f"Data too large. Max capacity: {max_bits // 8} bytes")
        
        # Create mask for LSB modification
        mask = (0xFF << bits_per_channel) & 0xFF
        
        # Hide data
        result = image_array.copy().flatten()
        data_idx = 0
        
        for i in range(len(result)):
            if data_idx < len(binary_data):
                # Extract bits to hide
                bits_to_hide = binary_data[data_idx:data_idx + bits_per_channel]
                if len(bits_to_hide) < bits_per_channel:
                    bits_to_hide = bits_to_hide.ljust(bits_per_channel, '0')
                
                # Modify LSBs
                result[i] = (result[i] & mask) | int(bits_to_hide, 2)
                data_idx += bits_per_channel
            else:
                break
        
        return result.reshape(image_array.shape)
    
    @staticmethod
    def extract_data(image_array: np.ndarray, bits_per_channel: int = 1) -> bytes:
        """Extract data using LSB technique"""
        if bits_per_channel < 1 or bits_per_channel > 8:
            raise SteganographyError("bits_per_channel must be between 1 and 8")
        
        # Create mask for LSB extraction
        mask = (1 << bits_per_channel) - 1
        
        # Extract binary data
        flat_image = image_array.flatten()
        binary_data = ""
        
        for pixel in flat_image:
            binary_data += format(pixel & mask, f'0{bits_per_channel}b')
        
        # Find end marker
        end_marker = '1111111111111110'
        end_pos = binary_data.find(end_marker)
        
        if end_pos == -1:
            raise SteganographyError("No hidden data found or data corrupted")
        
        binary_data = binary_data[:end_pos]
        
        # Convert binary to bytes
        if len(binary_data) % 8 != 0:
            binary_data = binary_data[:-(len(binary_data) % 8)]
        
        data = bytearray()
        for i in range(0, len(binary_data), 8):
            byte = binary_data[i:i+8]
            data.append(int(byte, 2))
        
        return bytes(data)


class DCTSteganography:
    """DCT-based steganography for better robustness"""
    
    @staticmethod
    def _block_dct(image_block: np.ndarray) -> np.ndarray:
        """Apply DCT to 8x8 block"""
        return fftpack.dct(fftpack.dct(image_block.T, norm='ortho').T, norm='ortho')
    
    @staticmethod
    def _block_idct(dct_block: np.ndarray) -> np.ndarray:
        """Apply inverse DCT to 8x8 block"""
        return fftpack.idct(fftpack.idct(dct_block.T, norm='ortho').T, norm='ortho')
    
    @staticmethod
    def hide_data(image_array: np.ndarray, data: bytes, quality_factor: float = 0.1) -> np.ndarray:
        """Hide data using DCT coefficients"""
        if len(image_array.shape) != 2:
            raise SteganographyError("DCT steganography requires grayscale image")
        
        binary_data = ''.join(format(byte, '08b') for byte in data)
        binary_data += '1111111111111110'  # End marker
        
        height, width = image_array.shape
        
        # Ensure dimensions are multiples of 8
        height = (height // 8) * 8
        width = (width // 8) * 8
        image_array = image_array[:height, :width]
        
        result = image_array.astype(np.float32)
        data_idx = 0
        
        for i in range(0, height, 8):
            for j in range(0, width, 8):
                if data_idx >= len(binary_data):
                    break
                
                # Extract 8x8 block and apply DCT
                block = result[i:i+8, j:j+8]
                dct_block = DCTSteganography._block_dct(block)
                
                # Hide bit in mid-frequency coefficient
                if data_idx < len(binary_data):
                    bit = int(binary_data[data_idx])
                    coeff_val = dct_block[2, 2]
                    
                    if bit == 1:
                        if coeff_val > 0:
                            dct_block[2, 2] = abs(coeff_val) + quality_factor
                        else:
                            dct_block[2, 2] = quality_factor
                    else:
                        if coeff_val > 0:
                            dct_block[2, 2] = -abs(coeff_val) - quality_factor
                        else:
                            dct_block[2, 2] = -quality_factor
                    
                    data_idx += 1
                
                # Apply inverse DCT
                result[i:i+8, j:j+8] = DCTSteganography._block_idct(dct_block)
        
        return np.clip(result, 0, 255).astype(np.uint8)
    
    @staticmethod
    def extract_data(image_array: np.ndarray) -> bytes:
        """Extract data from DCT coefficients"""
        if len(image_array.shape) != 2:
            raise SteganographyError("DCT steganography requires grayscale image")
        
        height, width = image_array.shape
        height = (height // 8) * 8
        width = (width // 8) * 8
        image_array = image_array[:height, :width].astype(np.float32)
        
        binary_data = ""
        
        for i in range(0, height, 8):
            for j in range(0, width, 8):
                # Extract 8x8 block and apply DCT
                block = image_array[i:i+8, j:j+8]
                dct_block = DCTSteganography._block_dct(block)
                
                # Extract bit from coefficient sign
                coeff_val = dct_block[2, 2]
                bit = '1' if coeff_val > 0 else '0'
                binary_data += bit
        
        # Find end marker
        end_marker = '1111111111111110'
        end_pos = binary_data.find(end_marker)
        
        if end_pos == -1:
            raise SteganographyError("No hidden data found or data corrupted")
        
        binary_data = binary_data[:end_pos]
        
        # Convert binary to bytes
        if len(binary_data) % 8 != 0:
            binary_data = binary_data[:-(len(binary_data) % 8)]
        
        data = bytearray()
        for i in range(0, len(binary_data), 8):
            byte = binary_data[i:i+8]
            data.append(int(byte, 2))
        
        return bytes(data)


class SteganalysisResistance:
    """Methods to improve resistance against steganalysis"""
    
    @staticmethod
    def add_noise(image_array: np.ndarray, noise_level: float = 0.1) -> np.ndarray:
        """Add subtle noise to mask steganographic modifications"""
        noise = np.random.normal(0, noise_level, image_array.shape)
        result = image_array.astype(np.float32) + noise
        return np.clip(result, 0, 255).astype(np.uint8)
    
    @staticmethod
    def chi_square_test(image_array: np.ndarray) -> float:
        """Perform chi-square test for LSB steganography detection"""
        if len(image_array.shape) == 3:
            image_array = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
        
        hist = cv2.calcHist([image_array], [0], None, [256], [0, 256])
        
        # Calculate expected vs observed frequencies for pairs
        chi_square = 0
        for i in range(0, 254, 2):
            expected = (hist[i] + hist[i+1]) / 2
            if expected > 0:
                chi_square += ((hist[i] - expected) ** 2 + (hist[i+1] - expected) ** 2) / expected
        
        # Calculate p-value
        p_value = 1 - chi2.cdf(chi_square, 127)
        return float(p_value)
    
    @staticmethod
    def histogram_analysis(original: np.ndarray, modified: np.ndarray) -> Dict[str, float]:
        """Analyze histogram differences"""
        if len(original.shape) == 3:
            original = cv2.cvtColor(original, cv2.COLOR_RGB2GRAY)
            modified = cv2.cvtColor(modified, cv2.COLOR_RGB2GRAY)
        
        hist_orig = cv2.calcHist([original], [0], None, [256], [0, 256])
        hist_mod = cv2.calcHist([modified], [0], None, [256], [0, 256])
        
        # Calculate histogram correlation and intersection
        correlation = cv2.compareHist(hist_orig, hist_mod, cv2.HISTCMP_CORREL)
        intersection = cv2.compareHist(hist_orig, hist_mod, cv2.HISTCMP_INTERSECT)
        
        return {
            'correlation': float(correlation),
            'intersection': float(intersection),
            'chi_square_p': SteganalysisResistance.chi_square_test(modified)
        }


class CryptoUtils:
    """Cryptographic utilities for secure steganography"""
    
    @staticmethod
    def derive_key(password: str, salt: bytes = None) -> Tuple[bytes, bytes]:
        """Derive encryption key from password"""
        if salt is None:
            salt = os.urandom(16)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key, salt
    
    @staticmethod
    def encrypt_data(data: bytes, password: str) -> Tuple[bytes, bytes]:
        """Encrypt data with password"""
        key, salt = CryptoUtils.derive_key(password)
        f = Fernet(key)
        encrypted_data = f.encrypt(data)
        return encrypted_data, salt
    
    @staticmethod
    def decrypt_data(encrypted_data: bytes, password: str, salt: bytes) -> bytes:
        """Decrypt data with password"""
        key, _ = CryptoUtils.derive_key(password, salt)
        f = Fernet(key)
        return f.decrypt(encrypted_data)


class SteganographyTool:
    """Main steganography tool class"""
    
    def __init__(self):
        self.supported_formats = ['.png', '.bmp', '.tiff']
        self.methods = {
            'lsb': LSBSteganography,
            'dct': DCTSteganography
        }
    
    def analyze_capacity(self, image_path: str, method: str = 'lsb', **kwargs) -> Dict[str, Any]:
        """Analyze hiding capacity of an image"""
        if not os.path.exists(image_path):
            raise SteganographyError(f"Image file not found: {image_path}")
        
        image = Image.open(image_path)
        image_array = np.array(image)
        
        if method == 'lsb':
            bits_per_channel = kwargs.get('bits_per_channel', 1)
            if len(image_array.shape) == 3:
                total_pixels = image_array.shape[0] * image_array.shape[1] * image_array.shape[2]
            else:
                total_pixels = image_array.size
            max_bits = total_pixels * bits_per_channel
        elif method == 'dct':
            if len(image_array.shape) == 3:
                image_array = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
            height, width = image_array.shape
            blocks = (height // 8) * (width // 8)
            max_bits = blocks
        else:
            raise SteganographyError(f"Unsupported method: {method}")
        
        return {
            'image_size': image.size,
            'image_mode': image.mode,
            'max_capacity_bits': max_bits,
            'max_capacity_bytes': max_bits // 8,
            'method': method,
            'parameters': kwargs
        }
    
    def hide_file(self, cover_image_path: str, data_file_path: str, output_path: str, 
                  method: str = 'lsb', password: str = None, **kwargs) -> Dict[str, Any]:
        """Hide a file in an image"""
        
        # Validate inputs
        if not os.path.exists(cover_image_path):
            raise SteganographyError(f"Cover image not found: {cover_image_path}")
        
        if not os.path.exists(data_file_path):
            raise SteganographyError(f"Data file not found: {data_file_path}")
        
        # Read data file
        with open(data_file_path, 'rb') as f:
            data = f.read()
        
        # Create metadata
        metadata = {
            'filename': os.path.basename(data_file_path),
            'size': len(data),
            'method': method,
            'parameters': kwargs
        }
        
        # Combine metadata and data
        metadata_json = json.dumps(metadata).encode('utf-8')
        combined_data = len(metadata_json).to_bytes(4, 'big') + metadata_json + data
        
        # Encrypt if password provided
        salt = None
        if password:
            combined_data, salt = CryptoUtils.encrypt_data(combined_data, password)
            if salt:
                combined_data = salt + combined_data
        
        return self.hide_data(cover_image_path, combined_data, output_path, method, **kwargs)
    
    def hide_data(self, cover_image_path: str, data: bytes, output_path: str, 
                  method: str = 'lsb', **kwargs) -> Dict[str, Any]:
        """Hide raw data in an image"""
        
        # Load cover image
        image = Image.open(cover_image_path)
        original_array = np.array(image)
        
        # Get steganography method
        if method not in self.methods:
            raise SteganographyError(f"Unsupported method: {method}")
        
        stego_class = self.methods[method]
        
        # Hide data - filter kwargs for each method
        if method == 'dct':
            if len(original_array.shape) == 3:
                # Convert to grayscale for DCT
                gray_array = cv2.cvtColor(original_array, cv2.COLOR_RGB2GRAY)
                original_array = gray_array
            
            # Filter kwargs for DCT method
            dct_kwargs = {k: v for k, v in kwargs.items() if k in ['quality_factor']}
            stego_array = stego_class.hide_data(original_array, data, **dct_kwargs)
        else:
            # Filter kwargs for LSB method  
            lsb_kwargs = {k: v for k, v in kwargs.items() if k in ['bits_per_channel']}
            stego_array = stego_class.hide_data(original_array, data, **lsb_kwargs)
        
        # Apply resistance techniques if requested
        if kwargs.get('add_noise', False):
            noise_level = kwargs.get('noise_level', 0.1)
            stego_array = SteganalysisResistance.add_noise(stego_array, noise_level)
        
        # Save stego image
        if len(stego_array.shape) == 2:
            stego_image = Image.fromarray(stego_array, 'L')
        else:
            stego_image = Image.fromarray(stego_array)
        
        stego_image.save(output_path)
        
        # Calculate quality metrics
        metrics = {
            'mse': ImageQualityMetrics.mse(original_array, stego_array),
            'psnr': ImageQualityMetrics.psnr(original_array, stego_array),
            'ssim': ImageQualityMetrics.ssim(original_array, stego_array)
        }
        
        # Steganalysis results
        steganalysis = SteganalysisResistance.histogram_analysis(original_array, stego_array)
        
        return {
            'output_path': output_path,
            'data_size': len(data),
            'method': method,
            'quality_metrics': metrics,
            'steganalysis': steganalysis,
            'parameters': kwargs
        }
    
    def extract_file(self, stego_image_path: str, output_dir: str = None, 
                     method: str = 'lsb', password: str = None, **kwargs) -> Dict[str, Any]:
        """Extract a file from a stego image"""
        
        # Extract raw data
        data = self.extract_data(stego_image_path, method, **kwargs)
        
        # Decrypt if password provided
        if password:
            if len(data) < 16:
                raise SteganographyError("Invalid encrypted data")
            salt = data[:16]
            encrypted_data = data[16:]
            data = CryptoUtils.decrypt_data(encrypted_data, password, salt)
        
        # Parse metadata
        if len(data) < 4:
            raise SteganographyError("Invalid data format")
        
        metadata_size = int.from_bytes(data[:4], 'big')
        if len(data) < 4 + metadata_size:
            raise SteganographyError("Invalid metadata")
        
        metadata_json = data[4:4+metadata_size]
        file_data = data[4+metadata_size:]
        
        try:
            metadata = json.loads(metadata_json.decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise SteganographyError("Invalid metadata format")
        
        # Save extracted file
        if output_dir is None:
            output_dir = os.path.dirname(stego_image_path)
        
        output_path = os.path.join(output_dir, metadata['filename'])
        
        with open(output_path, 'wb') as f:
            f.write(file_data)
        
        return {
            'output_path': output_path,
            'filename': metadata['filename'],
            'size': len(file_data),
            'method': metadata['method'],
            'parameters': metadata.get('parameters', {})
        }
    
    def extract_data(self, stego_image_path: str, method: str = 'lsb', **kwargs) -> bytes:
        """Extract raw data from a stego image"""
        
        if not os.path.exists(stego_image_path):
            raise SteganographyError(f"Stego image not found: {stego_image_path}")
        
        # Load stego image
        image = Image.open(stego_image_path)
        stego_array = np.array(image)
        
        # Get steganography method
        if method not in self.methods:
            raise SteganographyError(f"Unsupported method: {method}")
        
        stego_class = self.methods[method]
        
        # Extract data - filter kwargs for each method
        if method == 'dct':
            if len(stego_array.shape) == 3:
                # Convert to grayscale for DCT
                gray_array = cv2.cvtColor(stego_array, cv2.COLOR_RGB2GRAY)
                stego_array = gray_array
            
            # DCT extract doesn't need additional parameters
            data = stego_class.extract_data(stego_array)
        else:
            # Filter kwargs for LSB method
            lsb_kwargs = {k: v for k, v in kwargs.items() if k in ['bits_per_channel']}
            data = stego_class.extract_data(stego_array, **lsb_kwargs)
        
        return data


def main():
    """Command-line interface"""
    parser = argparse.ArgumentParser(description='Advanced Steganography Tool')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze image capacity')
    analyze_parser.add_argument('image', help='Path to cover image')
    analyze_parser.add_argument('--method', choices=['lsb', 'dct'], default='lsb')
    analyze_parser.add_argument('--bits-per-channel', type=int, default=1)
    
    # Hide command
    hide_parser = subparsers.add_parser('hide', help='Hide file in image')
    hide_parser.add_argument('cover_image', help='Path to cover image')
    hide_parser.add_argument('data_file', help='Path to file to hide')
    hide_parser.add_argument('output', help='Path for output stego image')
    hide_parser.add_argument('--method', choices=['lsb', 'dct'], default='lsb')
    hide_parser.add_argument('--password', help='Encryption password')
    hide_parser.add_argument('--bits-per-channel', type=int, default=1)
    hide_parser.add_argument('--quality-factor', type=float, default=0.1)
    hide_parser.add_argument('--add-noise', action='store_true')
    hide_parser.add_argument('--noise-level', type=float, default=0.1)
    
    # Extract command
    extract_parser = subparsers.add_parser('extract', help='Extract file from image')
    extract_parser.add_argument('stego_image', help='Path to stego image')
    extract_parser.add_argument('--output-dir', help='Output directory')
    extract_parser.add_argument('--method', choices=['lsb', 'dct'], default='lsb')
    extract_parser.add_argument('--password', help='Decryption password')
    extract_parser.add_argument('--bits-per-channel', type=int, default=1)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    tool = SteganographyTool()
    
    try:
        if args.command == 'analyze':
            result = tool.analyze_capacity(
                args.image, 
                args.method,
                bits_per_channel=args.bits_per_channel
            )
            print(json.dumps(result, indent=2))
            
        elif args.command == 'hide':
            kwargs = {
                'bits_per_channel': args.bits_per_channel,
                'quality_factor': args.quality_factor,
                'add_noise': args.add_noise,
                'noise_level': args.noise_level
            }
            
            result = tool.hide_file(
                args.cover_image,
                args.data_file,
                args.output,
                args.method,
                args.password,
                **kwargs
            )
            print(f"File hidden successfully!")
            print(f"Output: {result['output_path']}")
            print(f"PSNR: {result['quality_metrics']['psnr']:.2f} dB")
            print(f"SSIM: {result['quality_metrics']['ssim']:.4f}")
            
        elif args.command == 'extract':
            kwargs = {
                'bits_per_channel': args.bits_per_channel
            }
            
            result = tool.extract_file(
                args.stego_image,
                args.output_dir,
                args.method,
                args.password,
                **kwargs
            )
            print(f"File extracted successfully!")
            print(f"Output: {result['output_path']}")
            print(f"Size: {result['size']} bytes")
            
    except SteganographyError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()