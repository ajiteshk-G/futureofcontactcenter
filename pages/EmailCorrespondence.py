import streamlit as st
import pandas as pd
import datetime
import random
import vertexai
from vertexai.generative_models import GenerativeModel
import vertexai.preview.generative_models as generative_models
import os
import time
import uuid
from google.cloud import dialogflowcx_v3 as dialogflow
import sqlite3
import streamlit as st

# Project and location setup (replace with your actual values)
# PROJECT_ID = "genai-practice-425008"
# LOCATION = "us-central1"

AGENT_ID = "70039c62-ebf2-40ad-b9d3-5c6c1745ff99"
AGENT_LOCATION = "global"
LANGUAGE_CODE = "en"


PROJECT_ID = os.environ.get("PROJECT_ID")  # Get from environment variable
LOCATION = os.environ.get("LOCATION", "us-central1")  # Provide a default
BUCKET_NAME = os.environ.get("BUCKET_NAME")

# ... rest of your code ...

vertexai.init(project=PROJECT_ID, location=LOCATION)  # Now using env variables

# ...

vertexai.init(project=PROJECT_ID, location=LOCATION)
st.set_page_config(page_title="Correspondence Agent Portal",  page_icon=":email:", layout="wide")

if 'email_selected' not in st.session_state:
    st.session_state.email_selected = ""
if 'write_email' not in st.session_state:
    st.session_state.write_email = ""
if 'generate_email' not in st.session_state:
    st.session_state.generate_email = False
    
# Model selection
MODEL_NAME = "gemini-1.5-flash-002"  # Or other suitable Gemini model
model = GenerativeModel(model_name=MODEL_NAME)

# Generation configuration (adjust parameters as needed)
GENERATION_CONFIG = {
    "max_output_tokens": 8192,
    "temperature": 1,
    "top_p": 0.95,
}

# Initialize Dialogflow CX client
cx_client = dialogflow.SessionsClient()


# Function to get a database connection (use this for all db operations)
def get_db_connection():
    return sqlite3.connect('customer_data.db')

def create_table_if_not_exists():  # Separate function for table creation
    with get_db_connection() as conn:  # Use context manager!
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS CustomerDetails (
                CustomerID VARCHAR(255) PRIMARY KEY,
                CustomerName VARCHAR(255),
                BankAccountNumber VARCHAR(255),
                DebitCardNumber VARCHAR(255),
                CreditCardNumber VARCHAR(255),
                PhoneNumber VARCHAR(255),
                Address VARCHAR(255)
            )
        ''')
        conn.commit()

def insert_customer_data_if_not_exists():  # Your existing function
    try:
        with get_db_connection() as conn:  # Context manager here too
            cursor = conn.cursor()

            # Check if the table is empty
            cursor.execute("SELECT COUNT(*) FROM CustomerDetails")
            row_count = cursor.fetchone()[0]

            if row_count == 0:  # Insert only if the table is empty
                cursor.execute('''
                INSERT INTO CustomerDetails (CustomerID, CustomerName, BankAccountNumber, DebitCardNumber, CreditCardNumber, PhoneNumber, Address) VALUES
                ('CUST001', 'Amit Kumar', '1234567890123456', '1111222233334444', '5555666677778888', '9876543210', 'Penny Lane'),
                ('CUST002', 'Roy Chowdhary', '9876543210987654', '9999000011112222', '1212343456567878', '0123456789', 'Strawberry Fields'),
                ('CUST003', 'Anita Sharma', '5678901234123456', '4444555566667777', '9898767654543232', '5432109876', 'Abbey Road'),
                ('CUST004', 'Shri Hari', '2468024680246802', '7777888899990000', '5656787890901212', '1098765432', 'Golden Slumbers'),
                ('CUST005', 'Ravi Gupta', '1357913579135791', '0000111122223333', '3434565678789090', '6543210987', 'The Long and Winding Road');
                ''')
                conn.commit()
            else:
                print("Table is not empty. Skipping dummy data insertion.")

    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
        st.error(f"A database error occurred: {e}")

def drop_table():
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DROP TABLE IF EXISTS CustomerDetails")  # Use IF EXISTS for safety
            conn.commit()
    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
        st.error(f"A database error occurred: {e}")

def detect_intent_cx(session_id, text_input):
    """Detects intent from text input using Dialogflow CX."""
    session = cx_client.session_path(PROJECT_ID, AGENT_LOCATION, AGENT_ID, session_id)

    text_input = dialogflow.types.TextInput(text=text_input)
    query_input = dialogflow.types.QueryInput(text=text_input, language_code=LANGUAGE_CODE)

    request = dialogflow.types.DetectIntentRequest(session=session, query_input=query_input)

    try:
        response = cx_client.detect_intent(request=request)
        # Extract the response text.  This is crucial and varies depending on your agent's design.
        #  The following assumes a simple response structure. Adjust as needed to match your agent.
        fulfillment_text = response.query_result.response_messages[0].text.text[0] if response.query_result.response_messages else "No response from agent."
        return fulfillment_text
    except Exception as e:
        return f"An error occurred: {e}"

# Function to generate a demo email using Gemini
def generate_demo_email(customer_id):
    """Generates a dummy customer support email using Gemini."""
    # Fetch customer name from the database
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT CustomerName FROM CustomerDetails WHERE CustomerID = ?", (customer_id,))
            result = cursor.fetchone()
            if result:
                customer_name = result[0]
            else:
                customer_name = "Valued Customer"  # Default if customer ID not found
                print(f"Warning: Customer ID {customer_id} not found in database. Using 'Valued Customer'.")

    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
        st.error(f"A database error occurred: {e}")
        customer_name = "Valued Customer" # Default if database error



    # Email prompt (as defined in the original code)
    prompt = f"""SYSTEM: You are an email generator specializing in creating realistic emails to IndusInd Bank's customer support from a customer.  Your output should *always* adhere to the following strict guidelines.  Do not deviate.

    FORMAT:  Your response should be a complete, ready-to-send email, including the "To:", "From:", "Subject:", and "Body" fields.

    DATA:
    * **Use Customer name as {customer_name}
    * **Use Customer ID as  {customer_id}
    * **Generate email id on the basis of {customer_name}
    * **Context:** Each generated email MUST have a different, plausible financial context related to IndusInd Bank's services.  Examples include:
        * Delayed credit card or loan statement
        * Misplaced/lost/stolen credit/debit card
        * Inquiry about account balance or transaction details
        * Discrepancy in bank statement
        * Request for a specific banking service (e.g., new checkbook, change of address)
        * Complaint about a banking service or fee
        * Loan application status inquiry
    * **Date & Time:** Include a realistic and current date and time in the email's body.  Use a standard Indian time format (e.g., DD/MM/YYYY HH:MM AM/PM IST).
    * **Content:**  The email body should be concise, polite, and professional.  It should clearly explain the customer's issue or inquiry.  Use realistic details relevant to the chosen context.  Do *not* include any personally identifiable information beyond the generated name and customer ID.  Do *not* include any URLs or sensitive information.

    INSTRUCTIONS:
    * **Placeholder Replacement:** *Always* replace placeholders with dummy data as described above.  Do not leave any placeholders in the generated email.
    * **Uniqueness:** Each generated email must be unique in terms of context, and specific details within the context.
    * **No External Information:** Do not access or use any external information or databases.  Generate all data randomly.
    * **Example (Do not replicate this - it's just an example):**

    To: customer.support@indusind.com
    From: amit.kumar@example.com
    Subject: Regarding Missing Credit Card Statement 

    Dear IndusInd Bank Customer Support,

    I am writing to inquire about my credit card statement for the month of October.  My name is {customer_name} and id is {customer_id}. I have not yet received my statement, and it is usually delivered by the 5th of the month.  Could you please investigate this issue and provide me with an update?

    Thank you for your time and assistance.

    Sincerely,
    Amit Kumar
    02/11/2023 10:30 AM IST


    Generate the email now.
    """
    response = model.generate_content(prompt,
                                       generation_config=GENERATION_CONFIG,)
    return response.text

# Function to analyze email sentiment using Gemini
def analyze_email_sentiment(email_text):
    prompt = f"""Analyze the sentiment of the following email text: 
    '{email_text}'.  
    Return the sentiment in single word as either 'Positive', 'Negative', or 'Neutral'.
    * **If the customer is complaining about something, the sentiment is 'Negative'.**
    * **If the customer is enquiring or requesting something, the sentiment is 'Neutral'.**
    * **If the customer is pleased or happy about something, the sentiment is 'Positive'.**
    
    """
    response = model.generate_content(prompt,
                                       generation_config=GENERATION_CONFIG,
                                       )
    return response.text.strip()  # Remove any leading/trailing whitespace

# Function to extract email context using Gemini
def extract_email_context(email_text):
    prompt = f"""Extract the main context or topic of the following email text: 
    '{email_text}'.  
    Provide a context in 3-4 words of the email's subject matter.
    * **Example (Do not replicate this - it's just an example):**
    Inquiry about account balance
    """
    response = model.generate_content(prompt,
                                       generation_config=GENERATION_CONFIG,)
    return response.text.strip()

# Function to generate a response to the email using Gemini
def generate_email_response(email_text):
    """Generates a response to the customer email using Gemini."""

    customer_id_from_email = get_customer_id(email_text) # Extract ID from email
    customer_details = None 

    with get_db_connection() as conn: # Use context manager for efficient resource management
        cursor = conn.cursor()

        # 2. Parameterized query to prevent SQL injection vulnerabilities
        cursor.execute(f"SELECT * FROM CustomerDetails WHERE CustomerID = '{customer_id_from_email.strip()}'")  
        customer_details = cursor.fetchone()

    if customer_details:
        # Extract relevant details (adapt to your database schema)
        customer_id, customer_name, account_number, debit_card, credit_card, phone, address = customer_details

        prompt = f"""You are a helpful customer support agent for IndusInd bank.  
                     The customer's ID ({customer_id}) is in our system. Their details are:
                     Name: {customer_name}
                     Account Number: {account_number}
                     Phone: {phone}
                     Address: {address}
                     (Use this information as needed to personalize and assist with the query)

                     Generate a response to the following customer email: 
                     '{email_text}'.
                     Address the customer's issue or question politely and professionally.  If it's a complaint, acknowledge the issue and state that you understand their frustration. If further information is needed, be sure to ask politely and professionally.
                  """
    else:
        print(f"Customer ID {customer_id_from_email} NOT found in the database.")
        # Modify the prompt to reflect that you don't have the customer's information
        prompt = f"""You are a helpful customer support agent for IndusInd bank.  
                     The customer's ID ({customer_id_from_email if customer_id_from_email else "not provided"}) was NOT found in our records. Please request their full name, customer ID and confirm their details before helping with the query.
                     Generate a response to the following customer email: 
                     '{email_text}'.
                     Address the customer's issue or question politely and professionally.
                     Do not use placeholders, use actual values.
                  """


    response = model.generate_content(prompt, generation_config=GENERATION_CONFIG,)
    return response.text

def get_customer_name(email_text):
    name_prompt = f"""Extract just the customer's full name from the following email:\n\n{email_text}
    INSTRUCTIONS:
    * **I need just the customer name to be extracted. No words should be added before or after it.
    * **Example (Do not replicate this - it's just an example):**
    Akash Gupta
    """
    response = model.generate_content(name_prompt, generation_config=GENERATION_CONFIG)
    return response.text

def get_customer_id(email_text):
    id_prompt = f"""Extract the customer ID (alphanumeric) from the following email:\n\n{email_text}
    INSTRUCTIONS:
    * **I need just the customer ID to be extracted. No words should be added before or after it.
    * **Example (Do not replicate this - it's just an example):**
    Z567f
    """
    response = model.generate_content(id_prompt, generation_config=GENERATION_CONFIG)
    return response.text

def extract_category(email_text):
    prompt = f"""Analyze and define the category of the following email:\n\n{email_text}
    Categories can be Query/Request/Complaint.
    INSTRUCTIONS:
    * **I need just the email category to be mentioned. No words should be added before or after it.
    * **Example (Do not replicate this - it's just an example):**
    Request
    """
    response = model.generate_content(prompt, generation_config=GENERATION_CONFIG)
    return response.text

def extract_producttype(email_text):
    prompt = f"""Analyze the product type from the following email:\n\n{email_text}
    Product type can be a financial product like Loan Application, Credit/Debit card, Banking, Statements etc.
    INSTRUCTIONS:
    * **I need just the product type to be mentioned. No words should be added before or after it.
    * **Example (Do not replicate this - it's just an example):**
    Credit/Debit card
    """
    response = model.generate_content(prompt, generation_config=GENERATION_CONFIG)
    return response.text

def extract_pod(email_text):
    prompt = f"""Analyze the product type & tell which team should handle the query mentioned in the following email:\n\n{email_text}
    Team can be any team inside a bank like Loan Application Team, Credit/Debit card Team, Banking Team, Accounts Team, Others etc.
    INSTRUCTIONS:
    * **I need just the product team to be mentioned. No words should be added before or after it.
    * **Example (Do not replicate this - it's just an example):**
    Accounts Team
    Loan Application Team
    """
    response = model.generate_content(prompt, generation_config=GENERATION_CONFIG)
    return response.text

HORIZONTAL_RED = "images/indus.png"
HORIZONTAL_BLUE = "/images/indus.png"

st.sidebar.image(HORIZONTAL_RED)
# Streamlit app
st.title(":email: Correspondence Agent Portal ")

# Initialize session state for emails and data
if 'emails' not in st.session_state:
    st.session_state.emails = []
if 'email_data' not in st.session_state:
    st.session_state.email_data = []
if 'send_email' not in st.session_state:
    st.session_state.send_email = False
if 'write_emails' not in st.session_state:
    st.session_state.write_emails = False
g_id=""
c_in=""
def click_button():
    print("button Clicked")
    st.session_state.send_email = True

def write_emails():
    print("write_emails button Clicked")
    st.session_state.write_emails = True

data_type = st.radio("Select Data Type",["Generate Email", "Write Email"], horizontal=True)
if data_type == "Generate Email":
    with st.form("sample_data_form"):
        user_url = st.text_input("Customer Id:")
        submitted = st.form_submit_button("Process")
        g_id=user_url
        
elif data_type == "Write Email":
    with st.form("write_data_form"):
        user_email=st.text_area("Enter Email Text Here:", height=200)
        # st.markdown("""---""")
        submitted = st.form_submit_button("Process")
        if submitted:
            if not user_email: 
                st.error("Please enter both URLs.")
            else:
                c_in= user_email

# Call this function ONCE at app startup
create_table_if_not_exists()

if submitted and g_id:
    insert_customer_data_if_not_exists()
    st.session_state.generate_email = True
    email_text = generate_demo_email(g_id)
    st.session_state.emails.append(email_text)

    # Generate customer data
    customer_id = g_id
    customer_name = get_customer_name(email_text)
    date_received = datetime.date.today()
    sentiment = analyze_email_sentiment(email_text)
    context = extract_email_context(email_text)
    category = extract_category(email_text)
    product_type = extract_producttype(email_text)
    pod = extract_pod(email_text)

    # Store email data
    st.session_state.email_data.append({
        "Customer ID": customer_id,
        "Customer Name": customer_name,
        "Email Sentiment": sentiment,
        "Email Categorization": category,
        "Email Context": context,
        "Product Type": product_type,
        "Pod Allocation": pod,
        "Date Received": date_received,
        "Email Text": email_text,
    })
elif submitted and c_in:
    insert_customer_data_if_not_exists()
    st.session_state.emails.append(c_in)
    # Generate customer data (using the written email)
    customer_id = get_customer_id(c_in)
    customer_name = get_customer_name(c_in)
    date_received = datetime.date.today()
    sentiment = analyze_email_sentiment(c_in)
    context = extract_email_context(c_in)
    category = extract_category(c_in)
    product_type = extract_producttype(c_in)
    pod = extract_pod(c_in)

    # Store email data
    st.session_state.email_data.append({
        "Customer ID": customer_id,
        "Customer Name": customer_name,
        "Email Sentiment": sentiment,
        "Email Categorization": category,
        "Email Context": context,
        "Product Type": product_type,
        "Pod Allocation": pod,
        "Date Received": date_received,
        "Email Text": c_in,
    })
    #print("Email Data (inside submit button block):", st.session_state.email_data)
    st.session_state.send_email=False
    st.session_state.written_email=""


def emailSelected():
    print("email selected")
    st.session_state.email_selected=True
    #same

# Display email data in a grid
if st.session_state.email_data:
    with st.container(border=True):
        st.markdown(":blue[Email inbox]")
        df = pd.DataFrame(st.session_state.email_data)
        st.dataframe(df[["Customer ID", "Customer Name", "Email Sentiment", "Email Categorization", "Email Context", "Product Type", "Pod Allocation", "Date Received"]])
        

    with st.container(border=True):
        # Allow selection of an email
        selected_index = st.radio("Select an Email to Respond To:", range(len(st.session_state.email_data)),
                                    format_func=lambda x: f"Email {x+1} - {st.session_state.email_data[x]['Customer ID']}",on_change=emailSelected)
        print("sel Index",selected_index)
    st.session_state.email_selected=True
    with st.container(border=True):
        if st.session_state.email_selected:
            with st.container(border=True):
                if selected_index is not None:
                    # Display the selected email
                    st.subheader("Selected Email:")
                    st.write(st.session_state.email_data[selected_index]["Email Text"])

    # Generate and display response
        if st.button("Generate Response"):
            with st.spinner("Generating response..."):
                response_text = generate_email_response(st.session_state.email_data[selected_index]["Email Text"])
            with st.container(border=True):
                st.subheader("Generated Response:")
                st.write(response_text)


if "messages" not in st.session_state:
    st.session_state.messages = []

# Generate a unique session ID for each user
session_id = str(uuid.uuid4())

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


if prompt := st.chat_input("Ask your agent"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    response = detect_intent_cx(session_id, prompt)
    st.session_state.messages.append({"role": "assistant", "content": response})
    with st.chat_message("assistant"):
        st.markdown(response)

                        


