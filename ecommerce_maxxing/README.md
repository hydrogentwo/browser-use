# E-commerce Maxxing

**AI-Powered E-commerce Listing Optimizer**

Automate and optimize your e-commerce listings across multiple platforms using AI, computer vision, and browser automation.

## Features

### 1. **Photo Optimization**
- **Background Removal**: Automatically remove backgrounds from product photos for professional listings
- **Smart Photo Ordering**: AI analyzes sold listings from top sellers to determine the optimal photo order
- **Training Data**: Learns from successful listings to improve recommendations over time

### 2. **Product Identification**
- **OCR Text Extraction**: Extracts text from product photos (brand names, model numbers, sizes)
- **Reverse Image Search**: Searches Google, eBay, and other platforms to identify products
- **Automated Matching**: Combines OCR and image search for accurate product identification
- **User Feedback System**: Earn credits when you help train the system by confirming matches

### 3. **Intelligent Pricing**
- **Sold Listing Analysis**: Searches comparable sold items across platforms
- **Market Insights**: Analyzes price trends, velocity, and competitive landscape
- **Platform-Specific Recommendations**: Adjusts pricing based on platform fees and market conditions
- **Confidence Scoring**: Provides confidence levels for pricing recommendations

### 4. **Multi-Platform Listing**
- **Supported Platforms**:
  - eBay
  - Mercari
  - Poshmark
  - Depop
  - (More coming soon)
- **One-Click Listing**: Create listings on multiple platforms simultaneously
- **Auto-Delisting**: Automatically removes listings from other platforms when an item sells

### 5. **Platform Monitoring**
- **Message Management**: Monitor and respond to buyer messages across all platforms
- **Offer Tracking**: Track and respond to offers automatically
- **Competitor Analysis**: Monitor competitor listings for price changes, new items, and sold items
- **Real-time Alerts**: Get notified of important events

### 6. **Credit System**
- Earn credits by providing training data
- Help improve the AI by confirming product matches
- Redeem credits for premium features

## Installation

### Prerequisites
- Python 3.11+
- Tesseract OCR (for text extraction)

### Install Tesseract

**macOS:**
```bash
brew install tesseract
```

**Ubuntu/Debian:**
```bash
sudo apt-get install tesseract-ocr
```

**Windows:**
Download from: https://github.com/UB-Mannheim/tesseract/wiki

### Install Python Dependencies

```bash
cd ecommerce_maxxing
pip install -r requirements.txt
```

### Install Playwright Browsers

```bash
playwright install chromium
```

### Set Up Environment Variables

Create a `.env` file:

```bash
# Required
OPENAI_API_KEY=your_openai_api_key

# Platform Credentials (optional, for automation)
EBAY_USERNAME=your_ebay_username
EBAY_PASSWORD=your_ebay_password

MERCARI_USERNAME=your_mercari_username
MERCARI_PASSWORD=your_mercari_password

POSHMARK_USERNAME=your_poshmark_username
POSHMARK_PASSWORD=your_poshmark_password

DEPOP_USERNAME=your_depop_username
DEPOP_PASSWORD=your_depop_password

# Optional
HEADLESS=false  # Set to true for headless browser
```

## Usage

### Quick Start

1. **Add a Product**

```python
from ecommerce_maxxing import EcommerceMaxxingApp
import asyncio

async def main():
    app = EcommerceMaxxingApp()

    # Create a product
    product_id = app.db.add_product({
        'user_title': 'Nike Air Jordan 1',
        'user_description': 'Gently used, size 10',
        'condition': 'good',
    })

    print(f"Created product: {product_id}")

asyncio.run(main())
```

2. **Process Photos**

```python
# Remove backgrounds and optimize order
result = await app.process_product_photos(
    product_id='your-product-id',
    photo_paths=[
        'photos/photo1.jpg',
        'photos/photo2.jpg',
        'photos/photo3.jpg',
    ]
)

print(f"Optimized photo order: {result['optimized_order']}")
```

3. **Identify Product**

```python
# Use OCR and reverse image search
result = await app.identify_product(
    product_id='your-product-id',
    photo_paths=['photos/photo1.jpg']
)

print(f"Identified: {result['identification']}")
```

4. **Get Pricing Recommendation**

```python
# Analyze sold listings
pricing = await app.get_pricing_recommendation(
    product_id='your-product-id',
    platform='ebay'
)

print(f"Suggested price: ${pricing['suggested_price']}")
print(f"Price range: ${pricing['price_range']['min']} - ${pricing['price_range']['max']}")
```

5. **Create Listing**

```python
# List on multiple platforms
result = await app.create_listing_on_platform(
    product_id='your-product-id',
    platform_name='ebay',
    platform_credentials={
        'username': 'your_username',
        'password': 'your_password'
    }
)

print(f"Listing created: {result['url']}")
```

### CLI Usage

```bash
# Process photos
python -m ecommerce_maxxing.main process-photos \
  --product-id abc123 \
  --photos photo1.jpg photo2.jpg photo3.jpg

# Identify product
python -m ecommerce_maxxing.main identify \
  --product-id abc123 \
  --photos photo1.jpg

# Get pricing
python -m ecommerce_maxxing.main price \
  --product-id abc123 \
  --platform ebay

# Monitor platforms
python -m ecommerce_maxxing.main monitor
```

## Architecture

```
ecommerce_maxxing/
├── services/              # Core services
│   ├── background_remover.py
│   ├── photo_optimizer.py
│   ├── ocr_service.py
│   ├── image_search.py
│   ├── pricing_engine.py
│   ├── credit_system.py
│   └── training_data.py
│
├── platforms/             # Platform integrations
│   ├── base_platform.py
│   ├── ebay.py
│   ├── mercari.py
│   ├── poshmark.py
│   └── depop.py
│
├── models/                # Data models
│   ├── product.py
│   ├── listing.py
│   └── competitor.py
│
├── database/              # Data storage
│   └── db.py
│
├── main.py                # Main application
└── config.py              # Configuration
```

## How It Works

### Photo Optimization Pipeline

1. **Background Removal** (using rembg library)
   - Removes backgrounds from product photos
   - Optionally adds white background
   - Outputs clean, professional-looking images

2. **Photo Analysis**
   - Analyzes brightness, contrast, sharpness
   - Detects if photo shows main product or details
   - Identifies lifestyle vs. product photos

3. **Order Optimization**
   - Uses training data from sold listings
   - Calculates optimal position for each photo
   - First photo: main product, no background
   - Second photo: detail shots
   - Remaining: lifestyle, additional angles

### Product Identification

1. **OCR Extraction**
   - Uses Tesseract or EasyOCR
   - Extracts visible text from all photos
   - Identifies brands, model numbers, sizes

2. **Reverse Image Search**
   - Searches Google Images, eBay, etc.
   - Finds similar products
   - Groups results by similarity

3. **Matching Algorithm**
   - Combines OCR and image search results
   - Calculates confidence score
   - Returns most likely product match

### Pricing Engine

1. **Data Collection**
   - Searches sold listings on target platform
   - Filters by relevance (condition, recency)
   - Collects price, sold date, listing details

2. **Statistical Analysis**
   - Calculates mean, median, std dev
   - Identifies price ranges and trends
   - Determines market velocity

3. **Strategy Selection**
   - High demand: Price at upper range
   - Moderate demand: Price at median
   - Low demand: Price below median for faster sale

4. **Recommendation**
   - Suggests price with confidence score
   - Provides min/max range
   - Accounts for platform fees

## Training Data & Credits

### How Credits Work

1. **Earn Credits**:
   - Correct product match: **10 credits**
   - Pricing feedback: **5 credits**
   - Photo ordering feedback: **5 credits**
   - Condition feedback: **3 credits**

2. **Use Credits**:
   - Premium features
   - Priority processing
   - Advanced analytics

3. **Leaderboard**:
   - Top contributors earn recognition
   - Special badges and rewards

### Training Data Collection

The system learns from your feedback:
- Product matches you confirm
- Pricing outcomes (sold price, time to sell)
- Photo orderings you choose
- Platform performance data

All data is anonymized and used to improve the AI for everyone.

## Best Practices

### Photo Tips
- Use good lighting
- Include at least 3-4 photos
- Show different angles
- Include detail shots (tags, labels, flaws)
- Use the background removal feature for consistency

### Pricing Tips
- Start with AI recommendation
- Adjust based on your goals (quick sale vs. max profit)
- Monitor competitor prices
- Be willing to accept reasonable offers

### Listing Tips
- Use optimized titles and descriptions
- List on multiple platforms for maximum exposure
- Respond quickly to messages and offers
- Update listings if they're not getting views

## Roadmap

- [ ] Support for more platforms (Facebook Marketplace, Grailed, Vinted)
- [ ] Advanced competitor tracking
- [ ] Automated message responses
- [ ] Bulk listing tools
- [ ] Mobile app
- [ ] Analytics dashboard
- [ ] A/B testing for titles and descriptions
- [ ] Automated repricing
- [ ] Shipping label generation
- [ ] Inventory management

## Contributing

Contributions are welcome! Areas for improvement:
- Additional platform integrations
- Better photo analysis algorithms
- More sophisticated pricing models
- UI/UX improvements

## License

MIT License

## Disclaimer

This tool automates interactions with e-commerce platforms. Always:
- Follow each platform's Terms of Service
- Use your own credentials
- Don't abuse automation features
- Respect rate limits
- Be honest in your listings

The developers are not responsible for any violations of platform policies.

## Support

For issues, questions, or feature requests, please open an issue on GitHub.

---

**Happy selling! 🚀**
