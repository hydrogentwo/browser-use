import logging
from typing import List, Dict, Optional
from pathlib import Path
from PIL import Image
import re

logger = logging.getLogger(__name__)


class OCRService:
    """Service for extracting text from product photos using OCR"""

    def __init__(self):
        """Initialize the OCR service"""
        self._tesseract = None
        self._easyocr = None

    def _get_tesseract(self):
        """Lazy load pytesseract"""
        if self._tesseract is None:
            try:
                import pytesseract
                self._tesseract = pytesseract
            except ImportError:
                raise ImportError(
                    "pytesseract is required for OCR. "
                    "Install it with: pip install pytesseract"
                )
        return self._tesseract

    def _get_easyocr(self):
        """Lazy load easyocr"""
        if self._easyocr is None:
            try:
                import easyocr
                self._easyocr = easyocr.Reader(['en'])
            except ImportError:
                raise ImportError(
                    "easyocr is required for advanced OCR. "
                    "Install it with: pip install easyocr"
                )
        return self._easyocr

    async def extract_text_tesseract(self, image_path: str) -> List[str]:
        """
        Extract text from image using Tesseract OCR

        Args:
            image_path: Path to the image

        Returns:
            List of extracted text strings
        """
        try:
            pytesseract = self._get_tesseract()
            image = Image.open(image_path)

            # Extract text
            text = pytesseract.image_to_string(image)

            # Clean and split into lines
            lines = [line.strip() for line in text.split('\n') if line.strip()]

            logger.info(f"Extracted {len(lines)} text lines from {image_path}")
            return lines

        except Exception as e:
            logger.error(f"Error extracting text with Tesseract: {e}")
            return []

    async def extract_text_easyocr(self, image_path: str) -> List[Dict]:
        """
        Extract text from image using EasyOCR (more accurate for varied fonts)

        Args:
            image_path: Path to the image

        Returns:
            List of dictionaries with text and confidence scores
        """
        try:
            reader = self._get_easyocr()

            # Extract text with bounding boxes and confidence
            results = reader.readtext(image_path)

            # Format results
            extracted = [
                {
                    'text': text,
                    'confidence': confidence,
                    'bbox': bbox,
                }
                for bbox, text, confidence in results
            ]

            logger.info(f"Extracted {len(extracted)} text regions from {image_path}")
            return extracted

        except Exception as e:
            logger.error(f"Error extracting text with EasyOCR: {e}")
            return []

    async def extract_text(
        self,
        image_path: str,
        method: str = "tesseract",
    ) -> List[str]:
        """
        Extract text from image using specified method

        Args:
            image_path: Path to the image
            method: OCR method to use ("tesseract" or "easyocr")

        Returns:
            List of extracted text strings
        """
        if method == "tesseract":
            return await self.extract_text_tesseract(image_path)
        elif method == "easyocr":
            results = await self.extract_text_easyocr(image_path)
            return [r['text'] for r in results if r['confidence'] > 0.5]
        else:
            raise ValueError(f"Unknown OCR method: {method}")

    async def extract_from_multiple_photos(
        self,
        image_paths: List[str],
        method: str = "tesseract",
    ) -> Dict[str, List[str]]:
        """
        Extract text from multiple photos

        Args:
            image_paths: List of image paths
            method: OCR method to use

        Returns:
            Dictionary mapping image paths to extracted text
        """
        results = {}
        for image_path in image_paths:
            try:
                text = await self.extract_text(image_path, method)
                results[image_path] = text
            except Exception as e:
                logger.error(f"Failed to extract text from {image_path}: {e}")
                results[image_path] = []

        return results

    def identify_brands(self, text_lines: List[str]) -> List[str]:
        """
        Identify potential brand names from extracted text

        Args:
            text_lines: List of text strings

        Returns:
            List of identified brand names
        """
        # Common brand patterns
        brand_indicators = [
            r'nike', r'adidas', r'puma', r'reebok', r'under armour',
            r'lululemon', r'north face', r'patagonia', r'columbia',
            r'gucci', r'prada', r'louis vuitton', r'chanel', r'dior',
            r'apple', r'samsung', r'sony', r'microsoft', r'google',
            r'zara', r'h&m', r'gap', r'old navy', r'banana republic',
        ]

        brands = []
        for line in text_lines:
            line_lower = line.lower()
            for pattern in brand_indicators:
                if re.search(pattern, line_lower):
                    brands.append(line.strip())
                    break

        return list(set(brands))

    def identify_model_numbers(self, text_lines: List[str]) -> List[str]:
        """
        Identify potential model numbers from extracted text

        Args:
            text_lines: List of text strings

        Returns:
            List of identified model numbers
        """
        model_patterns = [
            r'[A-Z]{2,}\d{3,}',  # e.g., ABC123, XY1234
            r'\d{3,}[A-Z]{2,}',  # e.g., 123ABC
            r'[A-Z]\d{3,}',      # e.g., X1234
            r'model[:\s]+([A-Z0-9\-]+)',  # e.g., Model: ABC-123
            r'style[:\s]+([A-Z0-9\-]+)',  # e.g., Style: XYZ-456
        ]

        models = []
        for line in text_lines:
            for pattern in model_patterns:
                matches = re.findall(pattern, line, re.IGNORECASE)
                models.extend(matches)

        return list(set(models))

    def identify_sizes(self, text_lines: List[str]) -> List[str]:
        """
        Identify sizes from extracted text

        Args:
            text_lines: List of text strings

        Returns:
            List of identified sizes
        """
        size_patterns = [
            r'\b([XSMLXL]{1,4})\b',  # XS, S, M, L, XL, XXL, etc.
            r'\b(size[:\s]+[0-9XSML]+)\b',  # Size: M, Size: 10
            r'\b(\d+\s*["\'])\b',  # Inch measurements: 32"
            r'\b(\d+[W/L]?\s*x\s*\d+[W/L]?)\b',  # e.g., 32x34, 32W x 34L
        ]

        sizes = []
        for line in text_lines:
            for pattern in size_patterns:
                matches = re.findall(pattern, line, re.IGNORECASE)
                sizes.extend(matches)

        return list(set(sizes))

    async def extract_product_identifiers(
        self,
        image_paths: List[str],
    ) -> Dict[str, any]:
        """
        Extract and identify product information from images

        Args:
            image_paths: List of image paths

        Returns:
            Dictionary with extracted identifiers (brands, models, sizes, etc.)
        """
        # Extract text from all images
        all_text = []
        for image_path in image_paths:
            try:
                text = await self.extract_text(image_path, method="tesseract")
                all_text.extend(text)
            except Exception as e:
                logger.error(f"Error processing {image_path}: {e}")

        # Identify various product identifiers
        identifiers = {
            'all_text': all_text,
            'brands': self.identify_brands(all_text),
            'model_numbers': self.identify_model_numbers(all_text),
            'sizes': self.identify_sizes(all_text),
        }

        logger.info(f"Extracted identifiers: {identifiers}")
        return identifiers
