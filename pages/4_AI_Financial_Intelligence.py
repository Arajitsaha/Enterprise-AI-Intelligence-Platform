
# pages/4_AI_Financial_Intelligence.py

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date
from groq import Groq

# --------------------------------------------------
# AUTHENTICATION INTEGRATION
# --------------------------------------------------

from src.ui import require_login, render_sidebar
from src import activity

st.set_page_config(
    page_title="AI Financial Intelligence",
    page_icon="💰",
    layout="wide"
)

user = require_login()
render_sidebar(user)
uid = user["id"]

# --------------------------------------------------
# PAGE STYLING
# --------------------------------------------------

st.markdown("""
<style>
.main {
    background: linear-gradient(135deg, #0f172a, #1e1b4b);
}
.metric-card {
    background: linear-gradient(135deg, #312e81, #4338ca);
    padding: 20px;
    border-radius: 15px;
    color: white;
}
</style>
""", unsafe_allow_html=True)

st.title("💰 AI Financial Intelligence")

st.caption(
    "Financial analysis • Project estimation • Deal judgment • Negotiation simulation"
)

# --------------------------------------------------
# SIDEBAR FINANCIAL CONFIGURATION
# --------------------------------------------------

st.sidebar.header("Financial Configuration")

reporting_currency = st.sidebar.selectbox(
    "Reporting Currency",
    ["INR", "USD", "EUR", "GBP", "JPY", "AED"]
)

country = st.sidebar.selectbox(
    "Project Country",
    [
        "India",
        "United States",
        "United Kingdom",
        "Germany",
        "United Arab Emirates",
        "Japan",
        "Singapore"
    ]
)

project_name = st.sidebar.text_input(
    "Project / Deal Name",
    "Enterprise Project"
)

project_start_date = st.sidebar.date_input(
    "Project Start Date",
    date.today()
)

project_duration_months = st.sidebar.number_input(
    "Project Duration (Months)",
    min_value=1,
    max_value=120,
    value=12
)

# --------------------------------------------------
# EXCEL FINANCIAL CONTEXT
# --------------------------------------------------

uploaded_financial_context = ""

# --------------------------------------------------
# TABS
# --------------------------------------------------

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📊 Financial Dashboard",
    "📁 Balance Sheet Analyzer",
    "🧮 Project Cost Estimator",
    "🤖 Deal Evaluation",
    "🤝 Negotiation Simulator",
    "💬 AI Financial Chat"
])

# ==================================================
# TAB 1: FINANCIAL DASHBOARD
# ==================================================

with tab1:

    st.subheader("Financial Overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Investment", "₹80 Lakh")

    with col2:
        st.metric("Expected Revenue", "₹1.2 Crore")

    with col3:
        st.metric("Estimated Profit", "₹40 Lakh", "+50% ROI")

    with col4:
        st.metric("Financial Risk", "Medium")

    chart_data = pd.DataFrame({
        "Category": [
            "Material",
            "Labor",
            "Operations",
            "Contingency"
        ],
        "Cost": [
            4000000,
            2000000,
            1000000,
            1000000
        ]
    })

    fig = px.pie(
        chart_data,
        values="Cost",
        names="Category",
        hole=0.5,
        title="Project Cost Distribution"
    )

    st.plotly_chart(fig, use_container_width=True)

    revenue_data = pd.DataFrame({
        "Metric": [
            "Total Cost",
            "Expected Revenue",
            "Expected Profit"
        ],
        "Amount": [
            8000000,
            12000000,
            4000000
        ]
    })

    bar_chart = px.bar(
        revenue_data,
        x="Metric",
        y="Amount",
        color="Metric",
        title="Project Financial Summary"
    )

    st.plotly_chart(bar_chart, use_container_width=True)

# ==================================================
# TAB 2: BALANCE SHEET ANALYZER
# ==================================================

with tab2:

    st.subheader("Upload Financial Statements")

    uploaded_file = st.file_uploader(
        "Upload Balance Sheet / P&L / Cash Flow Excel",
        type=["xlsx", "xls"],
        key="financial_excel_upload"
    )

    if uploaded_file:

        try:

            excel_file = pd.ExcelFile(uploaded_file)

            selected_sheet = st.selectbox(
                "Select Excel Sheet",
                excel_file.sheet_names
            )

            df = pd.read_excel(
                uploaded_file,
                sheet_name=selected_sheet
            )

            st.write("### Uploaded Financial Data")

            st.dataframe(
                df,
                use_container_width=True
            )

            # Make Excel information available to the AI chat
            uploaded_financial_context = df.head(100).to_string(
                index=False
            )

            st.write("### Numerical Summary")

            numeric_df = df.select_dtypes(include="number")

            if not numeric_df.empty:

                st.dataframe(
                    numeric_df.describe(),
                    use_container_width=True
                )

                st.write("### Financial Data Visualization")

                chart_column = st.selectbox(
                    "Select Numeric Column",
                    numeric_df.columns
                )

                fig = px.bar(
                    df,
                    x=df.columns[0],
                    y=chart_column,
                    title=f"{chart_column} Analysis"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            st.success(
                "Financial statement uploaded successfully."
            )

        except Exception as e:

            st.error(
                f"Unable to process Excel file: {e}"
            )

# ==================================================
# TAB 3: PROJECT COST ESTIMATOR
# ==================================================

with tab3:

    st.subheader("Pre-Project Cost & Profit Estimation")

    col1, col2 = st.columns(2)

    with col1:

        material_cost = st.number_input(
            "Material Cost",
            min_value=0.0,
            value=4000000.0
        )

        labor_cost = st.number_input(
            "Labor Cost",
            min_value=0.0,
            value=2000000.0
        )

        operational_cost = st.number_input(
            "Operational Cost",
            min_value=0.0,
            value=1000000.0
        )

        contingency_percent = st.slider(
            "Contingency (%)",
            0,
            50,
            10
        )

    with col2:

        expected_revenue = st.number_input(
            "Expected Revenue",
            min_value=0.0,
            value=12000000.0
        )

        inflation_rate = st.number_input(
            "Annual Inflation Rate (%)",
            min_value=0.0,
            max_value=100.0,
            value=6.0
        )

        exchange_rate_change = st.number_input(
            "Expected Currency Change (%)",
            min_value=-50.0,
            max_value=100.0,
            value=0.0
        )

    # Base cost calculation

    base_cost = (
        material_cost
        + labor_cost
        + operational_cost
    )

    # Contingency calculation

    contingency_cost = (
        base_cost * contingency_percent / 100
    )

    estimated_cost = (
        base_cost + contingency_cost
    )

    # Inflation adjustment

    inflation_adjusted_cost = estimated_cost * (
        1 + inflation_rate / 100
    ) ** (project_duration_months / 12)

    # Currency adjustment

    currency_adjusted_cost = inflation_adjusted_cost * (
        1 + exchange_rate_change / 100
    )

    # Profit and ROI

    estimated_profit = (
        expected_revenue - currency_adjusted_cost
    )

    roi = (
        estimated_profit / currency_adjusted_cost * 100
        if currency_adjusted_cost > 0
        else 0
    )

    st.divider()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Estimated Total Cost",
        f"{currency_adjusted_cost:,.2f} {reporting_currency}"
    )

    col2.metric(
        "Estimated Profit",
        f"{estimated_profit:,.2f} {reporting_currency}"
    )

    col3.metric(
        "Estimated ROI",
        f"{roi:.2f}%"
    )

    if estimated_profit > 0:

        st.success(
            "The project is currently estimated to be profitable."
        )

    else:

        st.error(
            "The project is currently estimated to be loss-making."
        )

    cost_chart = pd.DataFrame({
        "Category": [
            "Material",
            "Labor",
            "Operations",
            "Contingency",
            "Inflation & Currency Impact"
        ],
        "Cost": [
            material_cost,
            labor_cost,
            operational_cost,
            contingency_cost,
            currency_adjusted_cost - estimated_cost
        ]
    })

    fig = px.bar(
        cost_chart,
        x="Category",
        y="Cost",
        title="Project Cost Breakdown"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==================================================
# TAB 4: DEAL EVALUATION
# ==================================================

with tab4:

    st.subheader("AI Deal Evaluation Engine")

    minimum_roi = st.number_input(
        "Minimum Acceptable ROI (%)",
        min_value=0.0,
        value=15.0
    )

    maximum_risk = st.selectbox(
        "Maximum Acceptable Risk",
        ["Low", "Medium", "High"]
    )

    contract_risk = st.select_slider(
        "Estimated Contract Risk",
        options=["Low", "Medium", "High"]
    )

    payment_delay_days = st.number_input(
        "Expected Payment Delay (Days)",
        min_value=0,
        max_value=365,
        value=30
    )

    if st.button("Evaluate Deal", type="primary"):

        if estimated_profit <= 0:

            decision = "REJECT"

            reasons = [
                "Expected profit is zero or negative.",
                "Current cost estimate is not commercially viable."
            ]

        elif roi < minimum_roi:

            decision = "RENEGOTIATE"

            reasons = [
                "ROI is below the minimum acceptable threshold.",
                "Reduce cost or negotiate higher revenue."
            ]

        elif contract_risk == "High":

            decision = "RENEGOTIATE"

            reasons = [
                "Contract risk is high.",
                "Review penalties, delivery obligations and payment terms."
            ]

        elif payment_delay_days > 90:

            decision = "RENEGOTIATE"

            reasons = [
                "Payment delay may create cash-flow pressure.",
                "Request milestone payments or advance payment."
            ]

        else:

            decision = "PROCEED"

            reasons = [
                "Expected profitability meets the defined ROI threshold.",
                "No high contract risk was selected."
            ]

        st.subheader(f"Decision: {decision}")

        for reason in reasons:

            st.write(f"• {reason}")

        st.info(
            "This is a rule-based preliminary assessment. "
            "A final decision requires validated financial data "
            "and review of the contract."
        )

# ==================================================
# TAB 5: NEGOTIATION SIMULATOR
# ==================================================

with tab5:

    st.subheader("Deal Negotiation & Edge-Case Simulator")

    scenario = st.selectbox(
        "Select Scenario",
        [
            "Expected Case",
            "Material Cost Increase 20%",
            "Revenue Decrease 20%",
            "Currency Depreciation 15%",
            "Payment Delay 120 Days",
            "Contract Penalty 10%",
            "Worst Case: Combined Risks"
        ]
    )

    penalty_percent = st.number_input(
        "Contract Penalty (%)",
        min_value=0.0,
        max_value=100.0,
        value=10.0
    )

    adjusted_material = material_cost
    adjusted_revenue = expected_revenue
    adjusted_cost = currency_adjusted_cost

    if scenario == "Material Cost Increase 20%":

        adjusted_material = material_cost * 1.20

        adjusted_cost += material_cost * 0.20

    elif scenario == "Revenue Decrease 20%":

        adjusted_revenue = expected_revenue * 0.80

    elif scenario == "Currency Depreciation 15%":

        adjusted_cost *= 1.15

    elif scenario == "Payment Delay 120 Days":

        st.warning(
            "A payment delay affects working capital and financing costs. "
            "Add a financing cost rate to calculate its exact impact."
        )

    elif scenario == "Contract Penalty 10%":

        adjusted_cost += expected_revenue * (
            penalty_percent / 100
        )

    elif scenario == "Worst Case: Combined Risks":

        adjusted_material = material_cost * 1.30

        adjusted_cost += (
            material_cost * 0.30
            + expected_revenue * 0.10
        )

        adjusted_revenue = expected_revenue * 0.80

    adjusted_profit = (
        adjusted_revenue - adjusted_cost
    )

    adjusted_roi = (
        adjusted_profit / adjusted_cost * 100
        if adjusted_cost > 0
        else 0
    )

    st.divider()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Scenario Revenue",
        f"{adjusted_revenue:,.2f} {reporting_currency}"
    )

    col2.metric(
        "Scenario Profit",
        f"{adjusted_profit:,.2f} {reporting_currency}"
    )

    col3.metric(
        "Scenario ROI",
        f"{adjusted_roi:.2f}%"
    )

    if adjusted_profit > 0:

        st.success(
            "The deal remains profitable under this scenario."
        )

    else:

        st.error(
            "The deal becomes loss-making under this scenario."
        )

    st.write("### Negotiation Suggestions")

    if adjusted_profit < 0:

        st.write("""
        - Negotiate a higher selling price.
        - Request an advance payment.
        - Reduce material or labor costs.
        - Add currency adjustment clauses.
        - Review contract penalty clauses.
        """)

    elif adjusted_roi < minimum_roi:

        st.write("""
        - Negotiate a better margin.
        - Request milestone-based payment.
        - Review the project scope.
        - Negotiate a price escalation clause.
        """)

    else:

        st.write("""
        - Current scenario appears financially viable.
        - Preserve the minimum acceptable margin.
        - Use payment milestones to reduce cash-flow risk.
        - Review currency and inflation clauses.
        """)

    st.caption(
        "Scenario outputs are estimates and depend on the inputs provided."
    )

# ==================================================
# TAB 6: GROQ AI FINANCIAL CHAT
# ==================================================

with tab6:

    st.subheader("💬 Groq AI Financial Assistant")

    st.caption(
        "Ask questions about project revenue, salary, costs, "
        "profit/loss, ROI, financial statements, and negotiation."
    )

    # Initialize chat history
    if "financial_chat_history" not in st.session_state:

        st.session_state.financial_chat_history = []

    # Load Groq API key
    try:

        groq_api_key = st.secrets.get(
            "GROQ_API_KEY",
            ""
        )

        if not groq_api_key:

            st.error(
                "GROQ_API_KEY is missing. "
                "Check your .streamlit/secrets.toml file."
            )

            st.stop()

        groq_client = Groq(
            api_key=groq_api_key
            )

    except Exception as e:

        st.error(
            f"Groq configuration error: {e}"
        )

        st.stop()

    # Financial project context
    financial_context = f"""
    PROJECT FINANCIAL CONTEXT

    Project Name: {project_name}
    Country: {country}
    Reporting Currency: {reporting_currency}
    Project Start Date: {project_start_date}
    Project Duration: {project_duration_months} months

    CURRENT PROJECT COST ESTIMATOR VALUES

    Material Cost: {material_cost:,.2f} {reporting_currency}
    Labor Cost: {labor_cost:,.2f} {reporting_currency}
    Operational Cost: {operational_cost:,.2f} {reporting_currency}

    Contingency Percentage: {contingency_percent}%
    Contingency Cost: {contingency_cost:,.2f} {reporting_currency}

    Base Cost: {base_cost:,.2f} {reporting_currency}
    Estimated Cost Before Inflation: {estimated_cost:,.2f} {reporting_currency}

    Inflation Rate: {inflation_rate}%
    Currency Change: {exchange_rate_change}%

    Inflation Adjusted Cost: {inflation_adjusted_cost:,.2f} {reporting_currency}
    Currency Adjusted Total Cost: {currency_adjusted_cost:,.2f} {reporting_currency}

    Expected Revenue: {expected_revenue:,.2f} {reporting_currency}
    Estimated Profit or Loss: {estimated_profit:,.2f} {reporting_currency}
    Estimated ROI: {roi:.2f}%

    UPLOADED EXCEL FINANCIAL DATA:

    {uploaded_financial_context if uploaded_financial_context else "No Excel financial statement has been uploaded."}

    PROFIT INTERPRETATION

    Positive profit means the project is profitable.
    Negative profit means the project is loss-making.
    """

    # Display existing conversation
    for message in st.session_state.financial_chat_history:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

    # Chat input
    user_prompt = st.chat_input(
        "Ask your financial question...",
        key="groq_financial_chat_input"
    )

    if user_prompt:

        # Add user message
        st.session_state.financial_chat_history.append({
            "role": "user",
            "content": user_prompt
        })

        with st.chat_message("user"):

            st.markdown(user_prompt)

        system_instruction = f"""
        You are an expert AI Financial Intelligence Assistant
        inside an Enterprise Financial Intelligence Platform.

        RESPONSIBILITIES:

        1. Analyze financial project scenarios.
        2. Calculate revenue, costs, profit, loss, and ROI.
        3. Explain calculations step by step.
        4. Analyze developer salaries, tester salaries, and expenses.
        5. Help evaluate financial deals.
        6. Suggest negotiation strategies.
        7. Explain financial statements.
        8. Identify financial risks.
        9. Answer follow-up questions using conversation history.

        RULES:

        - Use the supplied financial project context when relevant.
        - Do not invent financial values.
        - Ask for missing values when required.
        - Clearly mention the reporting currency.
        - Distinguish assumptions from actual data.
        - Show formulas when performing calculations.
        - Explain whether a project is profitable or loss-making.
        - Be professional and easy to understand.
        - Do not reveal API keys or secrets.
        - You are an AI assistant, not a certified financial advisor.

        FINANCIAL PROJECT CONTEXT:

        {financial_context}
        """

        # Prepare messages for Groq
        messages = [
            {
                "role": "system",
                "content": system_instruction
            }
        ]

        # Include conversation history
        messages.extend(
            st.session_state.financial_chat_history[-10:]
        )

        # Generate response
        with st.chat_message("assistant"):

            with st.spinner(
                "Groq AI is analyzing your financial question..."
            ):

                try:

                    response = groq_client.chat.completions.create(
                        model="openai/gpt-oss-20b",
                        messages=messages
                    )

                    assistant_response = (
                        response.choices[0].message.content
                    )

                    if not assistant_response:

                        assistant_response = (
                            "The AI did not return a response. "
                            "Please try asking again."
                        )

                    st.markdown(
                        assistant_response
                    )

                    st.session_state.financial_chat_history.append({
                        "role": "assistant",
                        "content": assistant_response
                    })

                except Exception as e:

                    st.error(
                        f"Groq API request failed: {e}"
                    )

    # Clear conversation
    if st.button(
        "🗑️ Clear Financial Chat",
        key="clear_financial_chat"
    ):

        st.session_state.financial_chat_history = []

        st.rerun()
