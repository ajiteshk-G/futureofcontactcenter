import streamlit as st
from audiorecorder import audiorecorder
import os
from google.cloud import storage
import uuid
import vertexai
import textwrap
from vertexai.generative_models import GenerativeModel, Part, SafetySetting,GenerationConfig
# Initialize Vertex AI (replace with your project ID and location)
# vertexai.init(project="genai-practice-425008", location="us-central1")
HORIZONTAL_RED = "images/indus.png"
HORIZONTAL_BLUE = "/images/indus.png"
st.set_page_config(page_title="Incoming Call Agent Portal",  page_icon=":telephone_receiver:", layout="wide")
st.sidebar.image(HORIZONTAL_RED, use_container_width=True)
colors = ["#4285F4", "#EA4335", "#FBBC05", "#34A853"]
st.title(":telephone_receiver: Cymbal Bank - Call Center")
container = st.container(border=True)

if 'button_clicked' not in st.session_state:
    st.session_state.button_clicked = ""
    
if 'gcs_uri' not in st.session_state:
    st.session_state.gcs_uri = ""
    
if 'summarized_audio' not in st.session_state:
    st.session_state.summarized_audio = ""


    
PROJECT_ID = os.environ.get("PROJECT_ID")  # Get from environment variable
LOCATION = os.environ.get("LOCATION", "us-central1")  # Provide a default
BUCKET_NAME = os.environ.get("BUCKET_NAME")

import base64

def generateDetails(gcs_uri):
    # uri1="gs://indusind_audio/recorded_audio.wav"
    print("uri1",gcs_uri)

    audio1 = Part.from_uri(
        mime_type="audio/wav",
        uri=gcs_uri,
    )

    model = GenerativeModel(
        "gemini-1.5-flash-002",
    )
        
    generation_config = {
        "max_output_tokens": 8192,
        "temperature": 1,
        "top_p": 0.95,
    }

    responses = model.generate_content(
      [audio1, textwrap.dedent(f"""Audio is the conversation between  Agent and  Customer. You are a conversation analyst specializing in banking discussions.  Your task is to transcribe a conversation between two individuals related to banking, identify each speaker's contributions, and analyze the overall sentiment of the conversation.

        Please follow these steps:

        1. Transcribe the conversation verbatim, separating each speaker's contribution. Use the following format:

        **Speaker A:** [Speaker A's words]
        **Speaker B:** [Speaker B's words]
        ...

        2. Analyze the overall sentiment expressed in the conversation. Consider the tone, language used, and topics discussed. Classify the sentiment as one of the following: positive, negative, neutral, or mixed.  Provide a brief (1-2 sentence) explanation for your sentiment classification.

        3. Output the transcribed conversation first, followed by your sentiment analysis.""")],
        generation_config=generation_config,
        safety_settings=safety_settings,
    )

    print(responses.text)
    return responses.text


safety_settings = [
    SafetySetting(
        category=SafetySetting.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
        threshold=SafetySetting.HarmBlockThreshold.OFF
    ),
    SafetySetting(
        category=SafetySetting.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
        threshold=SafetySetting.HarmBlockThreshold.OFF
    ),
    SafetySetting(
        category=SafetySetting.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
        threshold=SafetySetting.HarmBlockThreshold.OFF
    ),
    SafetySetting(
        category=SafetySetting.HarmCategory.HARM_CATEGORY_HARASSMENT,
        threshold=SafetySetting.HarmBlockThreshold.OFF
    ),
]


def upload_blob(BUCKET_NAME, destination_blob_name, source_file):
    """Uploads a file to the bucket."""
    # The ID of your GCS bucket
    # BUCKET_NAME = "your-bucket-name"
    # The ID of your GCS object
    # destination_blob_name = "storage-object-name"
    # The file to upload
    # file = file-object
    print("Inside Upload")
    print("Inside Upload Name",destination_blob_name)
    print("Inside Upload",source_file)
    storage_client = storage.Client()
    bucket = storage_client.bucket(BUCKET_NAME)
    blob = bucket.blob(destination_blob_name)
    
    blob.upload_from_filename(source_file,content_type="audio/wav")

    print(f"File {destination_blob_name} uploaded to {BUCKET_NAME}.")
    
    st.write("File:  ", destination_blob_name, "  uploaded.")

with st.container(border=True):
    st.markdown(":blue[Below Customer in Queue]")
    col1, col2,col3,col4 = st.columns(4)
    with col1:
        with st.container(border=True):
            st.image("images/c5.png")
            c1 = st.button("Pick Up",key="c1", type="primary")
    with col2:
         with st.container(border=True):
            st.image("images/c6.png")
            c2 = st.button("Pick Up",key="c2", type="primary")
    with col3:
         with st.container(border=True):
            st.image("images/c7.png")
            c3 = st.button("Pick Up",key="c3", type="primary")
    with col4:
         with st.container(border=True):
            st.image("images/c8.png")
            c4 = st.button("Pick Up",key="c4" , type="primary")
    # You can call any Streamlit command, including custom components:
    if c1 or c2 or c3 or c4:
        st.session_state.clicked=True

    if c1 or c2 or c3 or c4:
        st.session_state.button_clicked = True
    
    if st.session_state.button_clicked:
        with st.container(border=True):
            print("Button Pressed")
            audio = audiorecorder(start_prompt="Record...🎙️", stop_prompt="Recording... 🛑", custom_style={"backgroundColor": "lightblue"}, show_visualizer=True)
            if len(audio) > 0:
    # To play audio in frontend:
                try:
                    container = st.container(border=True)
                    container.write("***User:***")
                    print("#77")
                    uid = uuid.uuid4()
                    print("uid",uid)
                    # To save audio to a file
                    audio.export("audio.wav", format="wav")
                    # print("#80",uploaded_file)
                    
                    # upload_blob(BUCKET_NAME, uploaded_file_name, uploaded_file)
                    output_str = "ffmpeg -y -i audio.wav -ac 1 -ar 16000 recorded_audio.wav"
                    os.system(output_str)
                    
                    container.audio("recorded_audio.wav", autoplay=False)
                    
                    # Speech to Text
                    gcsuri=f"gs://{BUCKET_NAME}/recorded_audio.wav"
                    # gcs_uri = f"gs://{BUCKET_NAME}/{file_name}"
                    print("gcsuri",gcsuri)
                    st.session_state.gcs_uri=gcsuri
                    upload_blob(BUCKET_NAME, "recorded_audio.wav", "recorded_audio.wav" )
                    #query_transcribe = transcribe_speech("recorded_audio.wav", "en-IN")
                    print("gcsuri")
                    st.session_state.summarized_audio = generateDetails(gcsuri)
                    print("response",st.session_state.summarized_audio)
                    # Generate response
                    st.text_area("Transcribed Audio", value=st.session_state.summarized_audio, height=200)
                except Exception as e:
                 print(f'An error occurred: {e}')  # or st.error(f"An error occurred: {e}")
                 st.exception(e)
                    
                    

# # Example usage:
# if __name__ == "__main__":
#     try:
#         generateDetails()
#     except Exception as e:
#         print(f"An error occurred: {e}")