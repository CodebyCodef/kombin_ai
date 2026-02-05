# AI Virtual Try-On Application

A full-stack AI-powered virtual try-on application that allows users to upload their photo, specify body features, select clothing items, and generate a realistic model wearing those clothes using Google's Gemini AI.

## Features

- 📸 **Photo Upload**: Upload your photo for facial analysis
- 🤖 **AI Face Analysis**: Automatic detection of facial features, age, skin tone, and more
- 👤 **Body Customization**: Specify height, body type, and gender
- 👔 **Clothing Selection**: Describe the clothes you want to try on
- ✨ **AI Model Generation**: Generate a realistic full-body model wearing your selected outfit
- 💾 **Download Results**: Save your generated images

## Tech Stack

### Backend
- **Flask** - Python web framework
- **Google Gemini AI** - Image generation and analysis
- **Flask-CORS** - Cross-origin resource sharing

### Frontend
- **HTML5** - Structure
- **CSS3** - Premium glassmorphism design with animations
- **Vanilla JavaScript** - Interactive functionality

## Installation

### Prerequisites
- Python 3.8 or higher
- Google Gemini API key

### Setup Steps

1. **Clone or navigate to the project directory**
```bash
cd "c:\Users\muham\Desktop\Seçmeli Tasarım\kombin_ai"
```

2. **Install Python dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure API Key**
Ensure your `.env` file contains:
```
GEMINI_API_KEY=your_api_key_here
```

## Running the Application

### 1. Start the Backend Server

```bash
python api.py
```

The backend will start on `http://localhost:5000`

You should see:
```
🚀 Starting AI Virtual Try-On API Server...
📍 Server running on http://localhost:5000
```

### 2. Open the Web Application

Open `web/index.html` in your web browser, or use a local server:

**Option A: Using Python's built-in server**
```bash
cd web
python -m http.server 8080
```
Then visit `http://localhost:8080`

**Option B: Direct file access**
Simply open `web/index.html` in your browser

## How to Use

1. **Upload Your Photo**
   - Click the upload area or drag and drop your photo
   - Click "Analyze Face" to let AI analyze your features

2. **Specify Body Features**
   - Select your gender, height, and body type
   - Click "Continue to Clothing"

3. **Select Clothing**
   - Describe the clothing items you want to try on
   - Examples: "white button-up shirt", "blue denim jeans"
   - Click "Generate My Model"

4. **View Results**
   - Wait for the AI to generate your personalized model
   - Download the result or try different clothes

## API Endpoints

### Health Check
```
GET /api/health
```

### Analyze Face
```
POST /api/analyze-face
Body: { "photo": "base64_encoded_image" }
Response: { "analysis_id": "...", "analysis": {...}, "status": "success" }
```

### Generate Model
```
POST /api/generate-model
Body: {
  "face_analysis_id": "...",
  "body_features": {
    "gender": "male",
    "height": "tall",
    "body_type": "athletic"
  },
  "clothing": [
    {"type": "shirt", "description": "white button-up shirt"},
    {"type": "pants", "description": "blue jeans"}
  ]
}
Response: { "model_id": "...", "generated_image": "base64_image", "status": "success" }
```

### Get Model
```
GET /api/models/:id
Response: { "model_id": "...", "generated_image": "base64_image", "timestamp": "..." }
```

## Project Structure

```
kombin_ai/
├── api.py                  # Flask backend server
├── generate.py             # Original generation script
├── requirements.txt        # Python dependencies
├── .env                    # Environment variables (API keys)
├── web/
│   ├── index.html         # Main web interface
│   ├── style.css          # Styles (glassmorphism design)
│   └── app.js             # Frontend JavaScript logic
└── README.md              # This file
```

## Mobile App (Coming Soon)

A React Native mobile application is planned for future development, which will include:
- Camera integration for photo capture
- Native UI for better mobile experience
- Share functionality
- Offline storage of generated models

## Troubleshooting

### Backend server not starting
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Check that your `GEMINI_API_KEY` is set in `.env`

### "API server is not running" error
- Make sure `api.py` is running on port 5000
- Check if another application is using port 5000

### Image generation takes too long
- Gemini AI image generation can take 10-30 seconds
- Ensure you have a stable internet connection

### CORS errors
- Make sure the backend server is running with CORS enabled
- The backend already includes Flask-CORS configuration

## License

This project is for educational purposes.

## Credits

- **AI Model**: Google Gemini 2.0 Flash
- **Design**: Modern glassmorphism UI
- **Fonts**: Inter (Google Fonts)
