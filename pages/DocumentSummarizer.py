import streamlit as st
from vertexai.preview.language_models import TextGenerationModel
from vertexai.generative_models import GenerativeModel, GenerationConfig
import PyPDF2

# Initialize Vertex AI (replace with your project ID and location)
# vertexai.init(project="your-project-id", location="us-central1")
HORIZONTAL_RED = "images/cymbal.png"

st.sidebar.image(HORIZONTAL_RED)
colors = ["#4285F4", "#EA4335", "#FBBC05", "#34A853"]
st.title("Cymbal Bank - Document Summarizing Assistant")

# Initialize session state variables with default values
if 'summarized_doc' not in st.session_state:
    st.session_state.summarized_doc = ""
if 'bank_doc' not in st.session_state:
    st.session_state.bank_doc = ""

# Create two columns for the text boxes
col1, col2 = st.columns(2)

# Left text box
with col1:
    
    with st.expander("Upload your Bank Document here"):
            uploaded_file = st.file_uploader("Upload your doc which needs to be summarized:", type="pdf")
            if uploaded_file is not None:
                # Extract text from the PDF
                pdf_reader = PyPDF2.PdfReader(uploaded_file)
                bank_doc = ""
                for page in pdf_reader.pages:
                    bank_doc += page.extract_text()
                
                # Store branding guidelines in session state
                st.session_state.bank_doc = bank_doc
                st.success("Document uploaded successfully!")



    re_draft_button = st.button("Summarize Document")



import base64
import vertexai
from vertexai.generative_models import GenerativeModel, Part, SafetySetting


def generate(bank_doc):
    vertexai.init(project="mb-poc-352009", location="asia-south1")
    model = GenerativeModel(
        "gemini-1.5-flash-002",
    )
    prompt = f"""You are an expert in analyzing bank documents and extracting key information. You will receive bank documents as input. Your task is to provide a concise summary of the document and extract important key information in a key-value pair format.

     **Document Analysis:** Carefully analyze the provided bank document(s). {bank_doc}
   
    text2 =  **Summarization:**
    - Summarize the bank document concisely and accurately. Focus on the main points and key details.
    - Use clear and concise language, avoiding jargon or technical terms where possible.

     **Key Information Extraction:**
    - Extract important key information as much as possible from the document and present it in a key-value pair format. Get exact details rather than referring to present in document.
    

     **Output:**
    - Present the summary and key-value pairs in a clear and organized manner."""



    generation_config = {
        "max_output_tokens": 8192,
        "temperature": 1,
        "top_p": 0.95,
    }

    responses = model.generate_content(
        prompt,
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
    if st.session_state.bank_doc:
        with st.spinner("Summarizing..."):  # Show a spinner while summarizing
            summarized_doc= generate(st.session_state.bank_doc) 
            # Calls Vertex AI and stores the result
            st.session_state.summarized_doc = summarized_doc
            st.text_area("Summarized Document", value=st.session_state.summarized_doc, height=400)
        st.success("Summarization complete!")  # Indicate completion

