import os
import base64
import asyncio
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image
from io import BytesIO
from rembg import remove

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Get API key
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    print("ERROR: GEMINI_API_KEY not found")
    exit()

# Initialize Gemini client
client = genai.Client(api_key=API_KEY)


def decode_base64_image(base64_string):
    """Decode base64 to bytes"""
    if not base64_string:
        return None
    try:
        if ',' in base64_string:
            _, base64_string = base64_string.split(',', 1)
        return base64.b64decode(base64_string)
    except Exception as e:
        print(f"Error decoding image: {e}")
        return None


async def process_single_image(view_name, photo_bytes, clothing_images_dict):
    """
    Process a single view (User Photo + Reference Clothes -> Edited Photo)
    """
    if not photo_bytes:
        return view_name, None

    print(f"🔄 Processing {view_name} view...")
    
    try:
        content_parts = []
        
        # 1. The BASE Image
        content_parts.append("This is the BASE IMAGE of the person. You must preserve this person's face, body, and pose exactly:")
        content_parts.append(types.Part.from_bytes(data=photo_bytes, mime_type="image/png"))
        
        # 2. Clothing & Accessory References WITH EXPLICIT REPLACEMENT COMMANDS
        clothing_list = []
        accessory_types = ['bag', 'watch', 'hat', 'sunglasses', 'accessories']
        
        # Mapping generic API keys to specific Clothing Terms for the prompt
        type_mapping = {
            'upper_body': 'SHIRT',
            'lower_body': 'PANTS',
            'dresses': 'DRESS',
            'outerwear': 'JACKET/COAT'
        }
        
        for clothing_key, image_data in clothing_images_dict.items():
            if image_data:
                # Use mapped name if available, else original key
                display_name = type_mapping.get(clothing_key, clothing_key).upper()
                
                c_bytes = decode_base64_image(image_data)
                if c_bytes:
                    content_parts.append(f"━━━ REFERENCE {display_name} ━━━")
                    
                    # Different instruction for accessories vs clothing
                    if any(acc in clothing_key.lower() for acc in accessory_types):
                        content_parts.append(f"⚠️ MANDATORY: ADD this {display_name} to the person:")
                        content_parts.append(types.Part.from_bytes(data=c_bytes, mime_type="image/png"))
                        content_parts.append(f"✅ Action required: Place this {display_name} on the person. DO NOT skip this accessory!")
                    else:
                        content_parts.append(f"⚠️ IMPORTANT: REMOVE the person's current {display_name.lower()} and REPLACE with this:")
                        content_parts.append(types.Part.from_bytes(data=c_bytes, mime_type="image/png"))
                        content_parts.append(f"✅ Action required: Put this {display_name} ON the person, removing their original {display_name.lower()}.")
                    
                    clothing_list.append(clothing_key)
        
        if not clothing_list:
            print(f"   ⚠️ No clothes provided for {view_name}")
            return view_name, None

        # Custom strict instruction for pants if present
        pants_instruction = ""
        if 'lower_body' in clothing_list:
            pants_instruction = """
        👉 SPECIAL ATTENTION TO PANTS (COLOR CRITICAL):
           - You received a REFERENCE PANTS image.
           - You MUST generate these pants on the user with the EXACT REFERENCE COLOR.
           - ⛔ DO NOT KEEP THE ORIGINAL PANTS COLOR.
           - If original is BLACK and reference is BEIGE/KHAKI → Output MUST be BEIGE/KHAKI.
           - If you output black pants when reference is light → YOU FAILED.
           - Ignore the dark pixels of the original legs. RE-PAINT them with the reference color.
           """
           
        # Dynamic warning for Back View
        back_view_warning = ""
        if view_name == 'back':
            back_view_warning = """
        ⚠️⚠️ BACK VIEW WARNING - READ THIS ⚠️⚠️
           - You are processing the BACK VIEW.
           - The original image likely contains dark clothing.
           - DO NOT COPY THE ORIGINAL COLOR.
           - Look ONLY at the reference image for color.
           - If reference is light, output MUST be light.
           - IGNORE the dark pixels in the original image.
           """
        
        # 3. Prompt - STRICT REPLACEMENT ENFORCEMENT
        prompt = f"""
        TASK: PROFESSIONAL VIRTUAL TRY-ON
        
        🚨 CRITICAL: YOU MUST REPLACE ALL CLOTHING ITEMS 🚨
        
        INSTRUCTIONS:
        Replace the user's CURRENT clothing with the Reference Clothing provided.
        {pants_instruction}
        {back_view_warning}
        
        ⚠️ MANDATORY PATTERN & TEXTURE RULES (CRITICAL):
        1. COPY PATTERN EXACTLY:
           - If the reference is PLAID/CHECKERED (like a flannel shirt), the output MUST be plaid/checkered.
           - Ensure the pattern scale matches the reference (don't make checks too small or too big).
           - Do not invent new patterns. Look at the reference image!
           
        2. BACK VIEW ENFORCEMENT:
           - The Back View MUST show the pattern too!
           - Do not leave the back plain black/white if the front has a pattern.
           - Warp the pattern naturally around the back.
           - IGNORE the original clothing color. If reference is Plaid, Back MUST be Plaid.
        
        ⚠️ MANDATORY COLOR OVERRIDE RULES (ANTI-LEAKAGE):
        1. ERASE ORIGINAL COLORS:
           - The original clothing color is TOXIC. You must completely ignore it.
           - If original is DARK and reference is LIGHT → Output MUST be LIGHT.
           - Do not let the original color show through.
           
        2. PANTS COLOR CORRECTION:
           - Pant legs often retain the original color. THIS IS WRONG.
           - You MUST completely replace the pixel colors on the legs.
           - If the reference pants are Khaki/Beige, the legs MUST be Khaki/Beige.
        
        ⚠️ REPLACEMENT RULES:
        1. SHIRT/TOP:
           - Replace current top with reference.
           - Remove logos/text from original.
           - Copy correct color AND PATTERN from reference.
        
        2. PANTS/BOTTOMS:
           - Replace current pants with reference.
           - Ensure full leg coverage.
           
        3. ACCESSORIES (MANDATORY):
           - If sunglasses provided → PUT THEM ON THE FACE.
           - If hat provided → PUT IT ON THE HEAD.
           - If bag provided → ADD IT.
        
        4. PRESERVE IDENTITY:
           - Keep face, hair, body shape identical.
           - Keep background identical.
        
        🎯 FINAL TRUTH CHECK:
        - Is the PATTERN identical to the reference? (e.g. Plaid vs Plain)
        - Is the Back View showing the same pattern as the Front?
        - Did you erase the original colors?
        - If NO → YOU FAILED.
        
        REMEMBER: This is CLOTHING REPLACEMENT, not clothing addition or mixing!
        """
        
        content_parts.append(prompt)

        # Call Gemini - Using gemini-2.5-flash (the original model)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=content_parts,
            config=types.GenerateContentConfig(
                temperature=0.4,
                safety_settings=[
                    types.SafetySetting(
                        category="HARM_CATEGORY_DANGEROUS_CONTENT",
                        threshold="BLOCK_NONE"
                    ),
                    types.SafetySetting(
                        category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
                        threshold="BLOCK_NONE"
                    ),
                    types.SafetySetting(
                        category="HARM_CATEGORY_HATE_SPEECH",
                        threshold="BLOCK_NONE"
                    ),
                    types.SafetySetting(
                        category="HARM_CATEGORY_HARASSMENT",
                        threshold="BLOCK_NONE"
                    )
                ]
            )
        )
        
        generated_bytes = None
        if response.parts:
            for part in response.parts:
                if hasattr(part, 'inline_data') and part.inline_data:
                    generated_bytes = part.inline_data.data
                    print(f"   📦 Found image data: {len(generated_bytes)} bytes")
                    break
                elif hasattr(part, 'text') and part.text:
                    print(f"   📝 Model text response: {part.text[:200]}")
        
        if generated_bytes:
            print(f"   ✅ {view_name} generated successfully")
            return view_name, generated_bytes
        else:
            print(f"   ❌ {view_name} failed to generate content")
            if response.text:
                print(f"   ⚠️ Model Response Text: {response.text}")
            return view_name, None

    except Exception as e:
        print(f"   ❌ Error processing {view_name}: {e}")
        import traceback
        traceback.print_exc()
        return view_name, None


@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({"status": "healthy", "mode": "Gemini Virtual Try-On"})


@app.route('/api/preprocess-clothing', methods=['POST'])
def preprocess_clothing():
    try:
        data = request.get_json()
        if 'image' not in data:
            return jsonify({"error": "No image"}), 400
        
        image_bytes = decode_base64_image(data['image'])
        if not image_bytes:
            return jsonify({"error": "Invalid image data"}), 400

        img = Image.open(BytesIO(image_bytes))
        result = remove(img)
        
        # Add white bg for cleanliness
        bg = Image.new("RGBA", result.size, "WHITE")
        bg.paste(result, (0, 0), result)
        final = bg.convert("RGB")
        
        buffer = BytesIO()
        final.save(buffer, format='PNG')
        b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        return jsonify({
            "preprocessed_image": f"data:image/png;base64,{b64}",
            "status": "success"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/generate-model', methods=['POST'])
def generate_model():
    try:
        print("\n" + "="*60)
        print("🚀 NEW REQUEST - CLOTHING REPLACE")
        print("="*60)
        
        data = request.get_json()
        
        user_photos = data.get('user_photos', {})
        clothing_images = data.get('clothing_images', {})
        
        if not user_photos:
            return jsonify({"error": "No user photos provided"}), 400

        # Process all views
        tasks = []
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        for view in ['front', 'side', 'back']:
            if user_photos.get(view):
                photo_bytes = decode_base64_image(user_photos[view])
                tasks.append(process_single_image(view, photo_bytes, clothing_images))
        
        if not tasks:
            return jsonify({"error": "No user photos provided"}), 400

        results = loop.run_until_complete(asyncio.gather(*tasks))
        loop.close()
        
        # Format response with image compression for mobile
        response_images = {}
        for view_name, img_bytes in results:
            if img_bytes:
                # Compress image to reduce size for mobile transfer
                try:
                    img = Image.open(BytesIO(img_bytes))
                    
                    # Resize if too large (max 1024px on longest side)
                    max_size = 1024
                    if max(img.size) > max_size:
                        ratio = max_size / max(img.size)
                        new_size = tuple(int(dim * ratio) for dim in img.size)
                        img = img.resize(new_size, Image.Resampling.LANCZOS)
                    
                    # Convert to RGB if needed
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    
                    # Compress to JPEG with 70% quality (much smaller than PNG)
                    buffer = BytesIO()
                    img.save(buffer, format='JPEG', quality=70, optimize=True)
                    compressed_bytes = buffer.getvalue()
                    
                    original_size = len(img_bytes) / 1024
                    compressed_size = len(compressed_bytes) / 1024
                    print(f"   📦 {view_name}: {original_size:.1f}KB → {compressed_size:.1f}KB (saved {original_size-compressed_size:.1f}KB)")
                    
                    b64_img = base64.b64encode(compressed_bytes).decode('utf-8')
                    response_images[view_name] = f"data:image/jpeg;base64,{b64_img}"
                except Exception as e:
                    print(f"   ⚠️ Compression error for {view_name}, using original: {e}")
                    b64_img = base64.b64encode(img_bytes).decode('utf-8')
                    response_images[view_name] = f"data:image/png;base64,{b64_img}"
        
        if not response_images:
            return jsonify({"error": "Failed to generate any images"}), 500

        total_size = sum(len(v) for v in response_images.values()) / 1024 / 1024
        print(f"📤 Sending {len(response_images)} images, total size: {total_size:.2f}MB")
        
        response_data = {
            "generated_images": response_images,
            "status": "success"
        }
        
        # Create response with proper headers
        response = jsonify(response_data)
        response.headers['Content-Type'] = 'application/json; charset=utf-8'
        
        return response
        
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    print("="*60)
    print("🚀 KOMBIN AI - GEMINI VIRTUAL TRY-ON SERVICE")
    print("   Using Waitress Production Server (Mobile Compatible)")
    print("="*60)
    
    # Use waitress instead of Flask dev server for mobile compatibility
    from waitress import serve
    print("🌐 Server starting on http://0.0.0.0:5000")
    print("📱 Android Emulator: Use http://10.0.2.2:5000")
    print("💻 Web Browser: Use http://localhost:5000")
    print("="*60)
    serve(app, host='0.0.0.0', port=5000, threads=4)
