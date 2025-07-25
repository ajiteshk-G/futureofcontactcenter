import streamlit as st
import base64
import vertexai
from vertexai.generative_models import GenerativeModel, Part, SafetySetting

# Initialize Vertex AI (replace with your project ID and location)
# vertexai.init(project="your-project-id", location="us-central1")

from google.cloud import storage

bucket_name="paas-artifact"

def upload_blob(bucket_name, destination_blob_name, file):
    """Uploads a file to the bucket."""
    # The ID of your GCS bucket
    # bucket_name = "your-bucket-name"
    # The ID of your GCS object
    # destination_blob_name = "storage-object-name"
    # The file to upload
    # file = file-object

    storage_client = storage.Client()
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(destination_blob_name)
    
    blob.upload_from_file(file)

    print(f"File {destination_blob_name} uploaded to {bucket_name}.")
    st.write("File:  ", destination_blob_name, "  uploaded.")


HORIZONTAL_RED = "images/cymbal.png"
HORIZONTAL_BLUE = "/images/cymbal.png"

st.sidebar.image(HORIZONTAL_RED)
st.title("Cymbal Bank - vKYC")

# Initialize session state variables with default values
if 'kyc_video' not in st.session_state:
    st.session_state.kyc_video = ""
if 'bank_doc' not in st.session_state:
    st.session_state.bank_doc = ""

# Create two columns for the text boxes
col1, col2 = st.columns(2)

# Left text box
with col1:
    
    with st.expander("Upload the KYC Video here"):
            uploaded_file = st.file_uploader("Upload the KYC:", type="mp4")
                
            if uploaded_file is not None:
                upload_blob(bucket_name, uploaded_file.name, uploaded_file)
                print("Call ****")
                gcsuri="gs://"+bucket_name+"/"+uploaded_file.name
                
                st.session_state.kyc_video = gcsuri
                # Extract text from the PDF
                print("Call ****",st.session_state.kyc_video)
                
                # Store branding guidelines in session state
                # Store branding guidelines in session state
                st.success("Video uploaded successfully!")
                
    
        
with col2:
     with st.expander("Upload the Application Form here"):
            uploaded_file = st.file_uploader("Upload the Application Form to which KYC Should be matched:", type="pdf")
            if uploaded_file is not None:
                upload_blob(bucket_name, uploaded_file.name, uploaded_file)
                print("Call ****")
                gcsuri="gs://"+bucket_name+"/"+uploaded_file.name
                
                st.session_state.bank_doc = gcsuri
                # Extract text from the PDF
                print("Call ****",st.session_state.bank_doc)
                
                st.success("Document uploaded successfully!")

re_draft_button = st.button("Process KYC")


def processKYC(kyc_video,bank_doc):
    vertexai.init(
        project="mb-poc-352009",
        location="asia-south1",
    )
    
    uri1=str(st.session_state.kyc_video)
    uri2=str(st.session_state.bank_doc)
    print("uri1",uri1)
    text1 = f"""You are a bank auditor reviewing a customer's Video KYC process. Your task is to verify the information provided by the customer against various official documents and databases.  You will be provided with the video recording of the KYC process, the customer's application form, Aadhar card details, and a copy of their Pan card.  Please analyze these materials and answer the following questions with \"Yes,\" \"No,\" or \"Cannot Determine.\ along with Question" If any information is missing or unclear, respond with \"Cannot Determine\" and specify the missing information. pickup name from pan card and not fathers name
                    Video:"""
    video1 = Part.from_uri(
        mime_type="video/mp4",
        uri=uri1,
    )
    document1 = Part.from_uri(
        mime_type="application/pdf",
        uri=uri2,
    )
    text2 = """**Verification Questions:**
    1. Is Address for Communication provided?
    2. Is Aadhar address provided?
    3. Specimen Signature Obtained?
    4. Does the customer's mobile number match the mobile number linked with Aadhar?
    5. Is a customer email ID provided in the application form?
    6. Name as per Pancard?
    7. Name as per Aadhar Card?
    8. Is the mother's name provided in the application form?
    9. Is there a match of Father's Name as per Aadhar?
    10. Is DOB present in Aadhar and does it match the DOB provided in the Application form?
    11. Does the user photo match with the Aadhar photo?
    12. Is the address provided in the Aadhar card complete or acceptable?
    13. Does the specimen signature match with the signature in the Pancard?
    14. Pancard Copy provided: Is it original or a color photocopy?
    15. Person real or not?
    16. Any prompting being done?
    17. Any additional persons present in the video?"""
    textsi_1 = """You are an expert email assistant specializing in banking emails.  Your task is to analyze banking-related emails and extract key information."""

    model = GenerativeModel(
        "gemini-1.5-flash-002",
        system_instruction=[textsi_1]
    )
    
    generation_config = {
        "max_output_tokens": 8192,
        "temperature": 1,
        "top_p": 0.95,
    }

    responses = model.generate_content(
        [text1, video1, """Application:""", document1, text2],
        generation_config=generation_config,
        safety_settings=safety_settings,
    )

    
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
    

# Button to trigger summarization
if re_draft_button:
    print("Check $3")
    print(st.session_state.bank_doc)
    if st.session_state.bank_doc:
        with st.spinner("Processing KYC..."):  # Show a spinner while summarizing
            summarized_doc= processKYC(st.session_state.kyc_video,st.session_state.bank_doc) 
            # Calls Vertex AI and stores the result
            st.session_state.summarized_doc = summarized_doc
            st.text_area("Processed Response", value=st.session_state.summarized_doc, height=400)
        st.success("Processing complete!")  # Indicate completion

