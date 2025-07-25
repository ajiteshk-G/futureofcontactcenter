import streamlit as st
from vertexai.preview.language_models import TextGenerationModel
from vertexai.generative_models import GenerativeModel, GenerationConfig
import PyPDF2

# Initialize Vertex AI (replace with your project ID and location)
# vertexai.init(project="your-project-id", location="us-central1")
HORIZONTAL_RED = "images/cymbal.png"

st.sidebar.image(HORIZONTAL_RED)




# Initialize session state variables with default values
if 'user_email' not in st.session_state:
    st.session_state.user_email = ""
if 're_drafted_email' not in st.session_state:
    st.session_state.re_drafted_email = ""
if 'tone_of_email' not in st.session_state:
    st.session_state.tone_of_email = "Be more apologetic, but firm and pleasant"
if 'branding_guidelines' not in st.session_state:
    st.session_state.branding_guidelines = ""

# Create two columns for the text boxes
col1, col2 = st.columns(2)

# Left text box
with col1:
    st.text_area("Your Email", st.session_state.user_email, height=300, key="user_email")
    
    with st.expander("Upload your Branding Guidelines here"):
            uploaded_file = st.file_uploader("Upload your own Branding Guidelines here:", type="pdf")
            if uploaded_file is not None:
                # Extract text from the PDF
                pdf_reader = PyPDF2.PdfReader(uploaded_file)
                branding_guidelines = ""
                for page in pdf_reader.pages:
                    branding_guidelines += page.extract_text()
                
                # Store branding guidelines in session state
                st.session_state.branding_guidelines = branding_guidelines
                st.success("Branding guidelines uploaded successfully!")
    st.selectbox(
        'Choose your target tone:',
        ('Be more apologetic, but firm and pleasant',
         'Be pleasant and courteous',
         'Be more formal, business like and crisp'), key="tone_of_email")


    re_draft_button = st.button("Re-Draft Email")

    
# Function to generate the re-drafted email using Gemini
def generate_re_drafted_email(user_email, tone_of_email, branding_guidelines):
    # Construct the prompt for Gemini, including branding guidelines
    prompt = f"""Re-Draft this email to be more {tone_of_email}, keeping in mind the following branding guidelines: 
    {branding_guidelines}

    Do not print any other explanations, additional text or justification or exposition apart from the re-formatted response:

    {user_email}
    """

    # Load the Gemini-1.0-pro model
    model = GenerativeModel("gemini-1.0-pro")

    generation_config = GenerationConfig(
        temperature=0.1,
        max_output_tokens=800,
        top_p=1.0,
        top_k=40
    )
    # Call the Gemini API
    response = model.generate_content(
        prompt,
        generation_config=generation_config
    )
    return response.text

with col2:
    if re_draft_button:
        if st.session_state.user_email:
            # Generate the re-drafted email and update session state
            st.session_state.re_drafted_email = generate_re_drafted_email(
                st.session_state.user_email, 
                st.session_state.tone_of_email, 
                st.session_state.branding_guidelines  # Include branding guidelines
            )
        else:
            st.warning("Please enter your drafted email in the left text box.")

    st.text_area("Re-Drafted Email",  height=300, key="re_drafted_email")
    #st.label("Branding Guidelines:")
    #re_draft_button = col2.button("Re-Draft Email")
    
def on_click():
    st.session_state.user_email = ""
    st.session_state.re_drafted_email = ""
    st.session_state.tone_of_email = "Be more apologetic, but firm and pleasant"
    st.session_state.branding_guidelines = ""  # Clear branding guidelines

col2.button("Reset and Clear all text ", on_click=on_click)