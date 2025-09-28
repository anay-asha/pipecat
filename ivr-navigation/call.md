Verification steps:

By “Claim verification,” this often refers to:
1. Eligibility verification — confirming that the person is covered by Medicaid / OHP on the date of service, and that the service is in their benefit package.
2. Benefit / coverage verification — confirming that the specific procedure or service is covered under that person’s plan.
3. Processing / adjudication — when a provider submits a claim, the Medicaid system verifies the data, processes it, and determines payment or denial.
4. Follow-up / appeals / corrections — if the claim is denied or pended, there is a process to appeal, resubmit, or correct errors.

By “verification,” this often refers to:
1. Eligibility verification — confirming that the person is covered by Medicaid / OHP on the date of service, and that the service is in their benefit package.
2. Benefit / coverage verification — confirming that the specific procedure or service is covered under that person’s plan.
3. Processing / adjudication — when a provider submits a claim, the Medicaid system verifies the data, processes it, and determines payment or denial.
4. Follow-up / appeals / corrections — if the claim is denied or pended, there is a process to appeal, resubmit, or correct errors.

Insurance provider notes:

Oregon State Medicaid AVR -> 866-692-3864 -> asks national provider info first -> 4 digit PIN for the provider
Cigna -> 24 hour human representation 
Aetna -> +18886323862 (Working) -> asks patient info first
BlueCross BlueShield 1-800-676-2583
Medicare -> needs human ID


Test Curl commands
curl -X POST "http://localhost:7860/start" \
  -H "Content-Type: application/json" \
  -d '{
    "dialout_settings": {
      "phone_number": "+18002530838"
    },
    "patient_info": {
      "name": "Angela Arnold",
      "date_of_birth": "May 18, 1980",
      "npi": "1992818207",
      "tin": "38-2417349",
      "group_number": "L06959M002",
      "member_id": "K4A386W15408",
      "insurance_company": "Regence Blue Cross Blue Shield - Oregon (851)",
      "procedure_cpt_code": "90847",
      "procedure_name": "Family psychotherapy (with the patient present)"
    }
  }'


curl -X POST "http://localhost:7860/start" \
  -H "Content-Type: application/json" \
  -d '{
    "dialout_settings": {
      "phone_number": "+18002530838"
    },
    "patient_info": {
      "name": "Alana Noel Schneider",
      "date_of_birth": "December 04, 2001 ",
      "npi": "1992818207",
      "tin": "38-2417349",
      "group_number": "10040507",
      "member_id": "YVA230132447",
      "insurance_company": "Regence Blue Cross Blue Shield - Oregon (851)",
      "procedure_cpt_code": "90847",
      "procedure_name": "Family psychotherapy (with the patient present)"
    }
  }'


curl -X POST "http://localhost:7860/start" \
  -H "Content-Type: application/json" \
  -d '{
    "dialout_settings": {
      "phone_number": "+18002530838"
    },
    "patient_info": {
      "name": "Arianna Faith Levandoski",
      "date_of_birth": "September 15, 2001",
      "npi": "1992818207",
      "tin": "38-2417349",
      "group_number": "70000005",
      "member_id": "OUF010728433",
      "insurance_company": "Regence Blue Cross Blue Shield - Oregon (851)",
      "procedure_cpt_code": "90847",
      "procedure_name": "Family psychotherapy (with the patient present)"
    }
  }'

Working (Aetna): 

curl -X POST "http://localhost:7860/start" \
  -H "Content-Type: application/json" \
  -d '{
    "dialout_settings": {
      "phone_number": "+18886323862"
    },
    "patient_info": {
      "goal": "get as much information as possible about what procedures are covered by the insurance company",
      "name": "Analise Levy",
      "date_of_birth": "September 22, 2003",
      "npi": "1992818207",
      "tin": "38-2417349",
      "group_number": "19272801400001",
      "member_id": "W277846633",
      "insurance_company": "Aetna Health, Inc. (60054)",
    }
  }'


curl -X POST "http://localhost:7860/start" \
  -H "Content-Type: application/json" \
  -d '{
    "dialout_settings": {
      "phone_number": "+18886323862"
    },
    "patient_info": {
      "goal": "get the benefits breakdown for the procedure",
      "name": "Erica Tuttle",
      "date_of_birth": "February 11, 1987",
      "npi": "1992818207",
      "tin": "38-2417349",
      "group_number": "837079-018-00001",
      "member_id": "W246359455",
      "insurance_company": "Aetna Health, Inc. (60054)",
      "procedure_cpt_code": "G0103",
      "procedure_name": "Prostate-Specific Antigen (PSA) test"
    }
  }'


curl -X POST "http://localhost:7860/start" \
  -H "Content-Type: application/json" \
  -d '{
    "dialout_settings": {
      "phone_number": "+18666923864"
    },
    "patient_info": {
      "goal": "find out whether the procedure is covered by the insurance company, when asked for npi enter 1992818207#. Do not forget the # symbol after your outputs.",
      "name": "McKenna Morgan",
      "date_of_birth": "October 08, 1991",
      "npi": "1992818207",
      "tin": "38-2417349",
      "member_id": "PE701G9V",
      "insurance_company": "Medicaid Oregon (ORDHS)",
      "procedure_cpt_code": "G0103",
      "procedure_name": "Prostate-Specific Antigen (PSA) test"
    }
  }'

BlueCross BlueShield 1-800-676-2583
Cigna 1-800-997-1654 (Human)
