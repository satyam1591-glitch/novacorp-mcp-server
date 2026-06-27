import os, json, uvicorn
from fastmcp import FastMCP

# WHY read PORT from environment: Cloud Run injects it dynamically.
# Hardcoding 8080 would break if Cloud Run changes the port.
PORT = int(os.environ.get('PORT', '8080'))
mcp  = FastMCP('NovaCorp-Bank')

@mcp.tool
def check_loan_eligibility(
    applicant_name: str, annual_income_inr: float,
    loan_amount_inr: float, tenure_months: int,
    cibil_score: int, existing_emi_inr: float = 0.0
) -> str:
    """Check if home loan meets NovaCorp Bank RBI criteria."""
    r = 0.085/12; n = tenure_months
    emi = (loan_amount_inr * r * (1+r)**n) / ((1+r)**n - 1)
    dti = (existing_emi_inr + emi) / (annual_income_inr/12)
    lti = loan_amount_inr / annual_income_inr
    reasons, approved = [], True
    if cibil_score < 650: approved=False; reasons.append(f'CIBIL {cibil_score} below 650')
    if dti > 0.50:        approved=False; reasons.append(f'DTI {dti:.1%} exceeds 50%')
    if lti > 6:           approved=False; reasons.append(f'LTI {lti:.1f}x exceeds 6x')
    return json.dumps({'verdict': 'APPROVED' if approved else 'REJECTED',
                       'applicant_name': applicant_name,
                       'proposed_emi_inr': round(emi,2),
                       'dti_pct': round(dti*100,2), 'reasons': reasons})

if __name__ == '__main__':
    # WHY host 0.0.0.0: 127.0.0.1 is only visible inside the container.
    # 0.0.0.0 listens on all interfaces so Cloud Run can reach it.
    app = mcp.http_app(path='/mcp', stateless_http=True)
    uvicorn.run(app, host='0.0.0.0', port=PORT)
