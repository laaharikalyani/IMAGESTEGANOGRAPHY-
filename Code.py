import random
import string
import base64
from PIL import Image
import streamlit as st
import re
from datetime import datetime
from twilio.rest import Client

account_sid = # Twilio Account SID
auth_token =  # Twilio Auth Token
twilio_phone_number =  # Twilio phone number

 

# Function to validate phone number format
def validate_phone_number(phone):
    return bool(re.match(r"^\+\d{10,15}$", phone))

# Function to validate text input
def validate_text(text):
    return bool(text and len(text) <= 200)  # Limit text size to avoid overflow

# Function to validate uploaded image format
def validate_image(uploaded_image):
    try:
        img = Image.open(uploaded_image)
        return True
    except Exception:
        return False

# Function to generate a random 8-character key
def generate_key():
    key = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
    return key[:4], key[4:]

# Function to encode text into the image
def encode_text(image, text):
    encoded_image = image.copy()
    pixels = encoded_image.load()
    binary_text = ''.join(format(ord(char), '08b') for char in text) + '11111111'
    width, height = encoded_image.size
    idx = 0

    for y in range(height):
        for x in range(width):
            if idx < len(binary_text):
                pixel = list(pixels[x, y])
                pixel[0] = pixel[0] & ~1 | int(binary_text[idx])
                pixels[x, y] = tuple(pixel)
                idx += 1
            else:
                break
        if idx >= len(binary_text):
            break

    return encoded_image

# Function to decode text from the image
def decode_text(image):
    pixels = image.load()
    binary_text = ""
    width, height = image.size

    for y in range(height):
        for x in range(width):
            binary_text += str(pixels[x, y][0] & 1)

    binary_text_bytes = [binary_text[i:i+8] for i in range(0, len(binary_text), 8)]
    decoded_chars = []
    
    for byte in binary_text_bytes:
        if byte == '11111111':
            break
        decoded_chars.append(chr(int(byte, 2)))

    return ''.join(decoded_chars)

# Function to set single background image
def set_background(image_path):
    with open(image_path, "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode()
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-image: url("data:image/png;base64,{encoded_string}");
            background-size: cover;
            background-repeat: no-repeat;
            background-attachment: fixed;
        }}
        </style>
        """,
        unsafe_allow_html=True
    )

# Function to set custom styling
def set_custom_css():
    st.markdown(
        """
        <style>
        div[data-baseweb="tab"] > button {
            color: white !important;
            font-weight: bold;
        }
        input::placeholder,
        textarea::placeholder {
            color: white !important;
            opacity: 0.8;
        }
        .stAlert {
            font-weight: bold;
            font-size: large;
            color: white !important;
            background-color: #444 !important;
            border-radius: 5px;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

# Function to send SMS using Twilio
def send_key(receiver_number, key_half2):
    if not all([account_sid, auth_token, twilio_phone_number]):
        return "Twilio credentials are missing or incorrect!"

    client = Client(account_sid, auth_token)
    message_body = f"Your half of the decryption key is: {key_half2}"

    try:
        message = client.messages.create(
            body=message_body,
            from_=twilio_phone_number,
            to=receiver_number
        )
        return True
    except Exception as e:
        return f"Error sending SMS: {str(e)}"

# Streamlit UI Configuration
st.set_page_config(page_title="Image Steganography Tool", page_icon="🔒", layout="centered")


# Apply Single Background
set_background("background.jpeg")

# Apply Custom Styling
set_custom_css()

# Tabs Navigation
 
tab1, tab2, tab3 = st.tabs(["Home", "Encrypt", "Decrypt"])

 

 
# Home Tab
with tab1:
    st.title("🔒🗝️ Welcome to the Image Steganography Tool🔒🗝️")

    st.markdown("""
    Hide secret messages inside images and securely decrypt them using a unique key.
    Perfect for privacy, secure communication, and hidden data storage.
    
      ### Features of Our Tool:
    - *Securely Encrypt Messages*: Hide text within images using a split key system.  
    - *Efficient Decryption*: Easily retrieve hidden messages with the proper key. 
    
    ### How It Works:
    - Navigate to *Encrypt* to hide your message.
    - Navigate to *Decrypt* to retrieve hidden text.
    """)

     



# Encrypt Tab
with tab2:
    st.title("🔒 Encrypt Your Message")
    uploaded_image = st.file_uploader("Upload an image (PNG, JPEG, JPG)", type=["png", "jpeg", "jpg"])
    
    if uploaded_image:
        st.image(uploaded_image, caption="Uploaded Image Preview", use_column_width=True)

    text_to_encrypt = st.text_input("Enter the text to hide:")
    receiver_number = st.text_input("Enter receiver's phone number (with country code):")
    
    phone_error = None
    if receiver_number and not validate_phone_number(receiver_number):
        phone_error = "Invalid phone number format! Use +<CountryCode><Number>."

    if st.button("Encrypt and Save"):
        if uploaded_image and validate_image(uploaded_image):
            if not validate_text(text_to_encrypt):
                st.error("Invalid text! Ensure it is non-empty and within 200 characters.")
            elif phone_error:
                st.error(phone_error)
            else:
                try:
                    image = Image.open(uploaded_image).convert("RGB")
                except Exception as e:
                    st.error(f"Error processing image: {str(e)}")
                    st.stop()
                    

                # Generate keys
                half1, half2 = generate_key()
                st.session_state['key'] = (half1, half2)

                # Encode the text into the image
                encoded_image = encode_text(image, text_to_encrypt)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                encrypted_image_path = f"encrypted_image_{timestamp}.png"
                encoded_image.save(encrypted_image_path)

                # Send key via SMS
                key_sent = send_key(receiver_number, half2)
                if key_sent == True:
                    st.success("Image encrypted successfully! Receiver's key sent via SMS.")
                    st.write(f"Sender's Half Key: {half1}")
                    st.download_button("Download Encrypted Image", data=open(encrypted_image_path, "rb").read(), file_name=encrypted_image_path)
                else:
                    st.error(f"Failed to send key: {key_sent}")
        else:
            st.error("Invalid image! Upload a valid PNG, JPEG, or JPG.")

# Decrypt Tab
with tab3:
    st.title("🔓 Decrypt Your Message")

    uploaded_encoded_image = st.file_uploader("Upload the encrypted image", type=["png", "jpeg", "jpg"], key="decode")

    sender_half = st.text_input("Enter sender's half of the key:")
    receiver_half = st.text_input("Enter receiver's half of the key:")

    if st.button("Decrypt"):
        if uploaded_encoded_image and sender_half and receiver_half:
            full_key = sender_half + receiver_half
            stored_key = ''.join(st.session_state.get('key', ("", "")))

            if not stored_key:
                st.error("Encryption key not found. Encrypt an image first.")
                st.stop()

            if full_key == stored_key:
                try:
                    encoded_image = Image.open(uploaded_encoded_image).convert("RGB")
                    st.image(encoded_image, caption="Uploaded Encrypted Image", use_column_width=True)
                except Exception as e:
                    st.error(f"Failed to process encrypted image: {str(e)}")
                    st.stop()

                hidden_text = decode_text(encoded_image)
                st.success("Decryption Successful!")
                st.write(f"Hidden Text: {hidden_text}")
            else:
                st.error("Invalid key! Decryption failed.")
        else:
            st.error("Upload an encrypted image and enter both halves of the key.")
