from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
import os
import requests
import base64
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # or restrict to your host later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

@app.post("/test-image")
async def analyze(file: UploadFile = File(...)):
    # Check for API Key
    if not OPENROUTER_API_KEY:
        print("ERROR: OPENROUTER_API_KEY environment variable not set.")
        return JSONResponse(
            status_code=500,
            content={"error": "OPENROUTER_API_KEY environment variable not set"}
        )

    # Convert file to base64
    try:
        content = await file.read()
        b64_image = base64.b64encode(content).decode("utf-8")
    except Exception as e:
        print(f"Error reading or encoding file: {e}")
        return JSONResponse(status_code=400, content={"error": "Error processing uploaded file."})

    # Send request to OpenRouter
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "HTTP-Referer": "http://localhost", # Optional, but recommended
        "X-Title": "Image to Code App" # Optional, but recommended
    }

    payload = {
        "model": "qwen/qwen2.5-vl-32b-instruct:free",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Describe this UI and output JSON + HTML/CSS/JS code"},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{b64_image}"
                        }
                    }
                ]
            }
        ]
    }

    try:
        print("Sending request to OpenRouter API...")
        r = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload
        )
        r.raise_for_status()  # Raises an HTTPError for bad responses (4xx or 5xx)

        response_json = r.json()
        print("Full response from OpenRouter:")
        print(response_json)  # Log the full response to the console

        return JSONResponse(content=response_json)

    except requests.exceptions.HTTPError as e:
        print(f"HTTP Error: {e.response.status_code} - {e.response.text}")
        return JSONResponse(
            status_code=e.response.status_code,
            content={"error": "Failed to get response from OpenRouter", "details": e.response.text}
        )
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return JSONResponse(
            status_code=500,
            content={"error": "An unexpected server error occurred."}
        )
