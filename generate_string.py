import base64
import os

# --- CONFIGURATION ---
IMAGE_FILE_TO_CONVERT = "logo.png"
OUTPUT_TEXT_FILE = "logo_string.txt"
# ---------------------

def convert_image_to_base64_string():
    """
    Reads an image file and saves its Base64 string to a text file.
    """
    
    # Check if the image file exists
    if not os.path.exists(IMAGE_FILE_TO_CONVERT):
        print(f"Error: '{IMAGE_FILE_TO_CONVERT}' not found.")
        print(f"Please make sure your logo file is in this folder and named correctly.")
        return

    try:
        with open(IMAGE_FILE_TO_CONVERT, "rb") as f:
            # Read the entire image file in binary mode
            image_data = f.read()
            
            # Encode the binary data into Base64
            base64_bytes = base64.b64encode(image_data)
            
            # Decode the Base64 bytes into a text string
            base64_string = base64_bytes.decode('utf-8')
            
            # Write that clean string to a new text file
            with open(OUTPUT_TEXT_FILE, "w") as out_f:
                out_f.write(base64_string)
                
            print(f"\nSuccess! A new file has been created:")
            print(f"'{OUTPUT_TEXT_FILE}'")
            print("\nOpen this file, copy the entire string, and paste it into your 'scam_detector_widget.py' script.")

    except Exception as e:
        print(f"An error occurred during conversion: {e}")

if __name__ == "__main__":
    convert_image_to_base64_string()