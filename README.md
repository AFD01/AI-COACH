HOW TO RUN THE INTERFACE

STEP 1 : CREATE THE FOLDERS THAT IN THE BELOW ORDER

AI_COACH/
│
├── app.py
└── .streamlit/
    └── secrets.toml

STEP 2 : IN SECRETS FOLDER
[email]
sender = "your email id "
password = "your email app generated password"

#this is important to send conformation email to candidates

STEP 3 : HOW TO RUN
* OPEN TERMINAL ON THE VS STUDIO
* RUN THIS CD C:\AI_COACH
* RUN uv run streamlit run app.py
