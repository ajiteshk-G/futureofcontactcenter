# Use a suitable Python base image
FROM python:3.9

RUN apt-get -y update
RUN apt-get -y upgrade
RUN apt-get install -y ffmpeg

# Set the working directory inside the container
WORKDIR /app

# Copy requirements file
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY . .

# Expose the port Streamlit uses
EXPOSE 8501

# Command to run on container start
CMD ["streamlit", "run", "Future Of Contact Center.py", "--server.port=8080"]
