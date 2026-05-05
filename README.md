AI-Assisted Vendor Onboarding Review:
git clone https://github.com/anuj-gaikwad-3/vendor-onboarding-ai.git

This project demonstrates an AI-assisted vendor onboarding review system for an automotive OEM.

The system helps procurement teams review vendor submissions, identify compliance gaps, and make explainable onboarding decisions.

🎯 What It Solves

Reduces manual review of vendor onboarding documents

Improves consistency in compliance checks

Highlights risks and missing information early

Supports scalable vendor onboarding

🧠 How It Works

Vendors submit structured TXT onboarding documents

AI evaluates submissions against onboarding criteria

AI recommends:

Approve

Reject

Needs Clarification

AI cites exact fields as evidence

Final decision remains with humans

📁 Project Structure
vendor_onboarding_app/

├── app.py

├── llm_client.py

├── onboarding_docs/

├── requirements.txt

├── .env

└── README.md

⚙️ Setup & Run

pip install -r requirements.txt

streamlit run app.py


Create a .env file:

GEMINI_API_KEY="your_api_key_here"

MODEL_NAME=models/gemini-2.5-flash

⚠️ Note

This is a decision-support system, not an automated approval tool.
