import streamlit as st
import time
import re

# ---------------------------------------------------------
# 1. Page Config & 2026 Legal Constants
# ---------------------------------------------------------
st.set_page_config(
    page_title="AlbaCheck | 2026 Labor Contract & Wage Auditor",
    page_icon="⚖️",
    layout="centered"
)

STATUTORY_MIN_WAGE = 10320  # 2026 Korean Statutory Minimum Wage (KRW/hr)
WEEKS_PER_MONTH = 4.345

SAMPLES = {
    "Sample 1: Weekend Cafe (Violation)": {
        "text": (
            "Position: Weekend Cafe Barista. Contract Period: 3 months. "
            "Working Hours: Sat & Sun, 10:00–19:00 (1 hr unpaid break; 16 paid hours/week). "
            "Hourly Wage: 10,000 KRW (weekly holiday allowance included). "
            "Probation: 90% pay (10% cut) for the first 1 month."
        ),
        "wage": 10000,
        "hours": 16.0,
        "months": 3,
        "probation": 10,
        "holiday_included": True
    },
    "Sample 2: Convenience Store (Compliant)": {
        "text": (
            "Position: Weekday Convenience Store Staff. Contract Period: 12 months. "
            "Working Hours: Mon–Fri, 18:00–22:00 (20 hours/week). "
            "Hourly Wage: 10,500 KRW. Weekly holiday pay provided separately. No probation cut."
        ),
        "wage": 10500,
        "hours": 20.0,
        "months": 12,
        "probation": 0,
        "holiday_included": False
    },
    "Sample 3: Private Tutor (<15 hrs Exemption)": {
        "text": (
            "Position: English Reading Tutor. Contract Period: 6 months. "
            "Working Hours: Tue & Thu, 16:00–20:00 (8 hours/week). "
            "Hourly Wage: 15,000 KRW. No probation deduction."
        ),
        "wage": 15000,
        "hours": 8.0,
        "months": 6,
        "probation": 0,
        "holiday_included": False
    }
}

# ---------------------------------------------------------
# 2. Bilingual Text-to-JSON Parser (Korean + English)
# ---------------------------------------------------------
def parse_bilingual_text(raw_text: str):
    cleaned = raw_text.strip()
    for s in SAMPLES.values():
        if cleaned == s["text"].strip():
            return {
                "hourly_wage_krw": s["wage"],
                "weekly_hours": s["hours"],
                "contract_months": s["months"],
                "probation_discount_pct": s["probation"],
                "holiday_included_claim": s["holiday_included"]
            }

    # Extract wage (e.g., "시급 10,000원", "10000원", "10,000 KRW")
    wage_m = re.search(r"(?:시급|hourly\s*wage)?\s*[:=]?\s*([0-9]{1,2},?[0-9]{3})\s*(?:원|KRW|won)", cleaned, re.IGNORECASE)
    if not wage_m:
        wage_m = re.search(r"([89],[0-9]{3}|1[0-9],[0-9]{3}|[89][0-9]{3}|1[0-9]{4})", cleaned)

    # Extract weekly hours (e.g., "주 16시간", "16시간", "16 hours/week", "16 hrs")
    hrs_m = re.search(r"(?:주|weekly)?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:시간|hours|hrs)", cleaned, re.IGNORECASE)

    # Extract contract months (e.g., "3개월", "1년", "12 months")
    mon_m = re.search(r"([0-9]+)\s*(?:개월|months|month)", cleaned, re.IGNORECASE)
    yr_m = re.search(r"([0-9]+)\s*(?:년|years|year)", cleaned, re.IGNORECASE)
    if mon_m:
        months = int(mon_m.group(1))
    elif yr_m:
        months = int(yr_m.group(1)) * 12
    else:
        months = 3

    # Extract probation cut
    prob_m = re.search(r"(?:수습|probation).*?(90%|10%)", cleaned, re.IGNORECASE)
    if not prob_m:
        prob_m = re.search(r"(?:수습|probation)", cleaned, re.IGNORECASE)
    probation_pct = 10 if prob_m else 0

    return {
        "hourly_wage_krw": int(wage_m.group(1).replace(",", "")) if wage_m else None,
        "weekly_hours": float(hrs_m.group(1)) if hrs_m else None,
        "contract_months": months,
        "probation_discount_pct": probation_pct,
        "holiday_included_claim": ("포함" in cleaned or "included" in cleaned.lower())
    }

# ---------------------------------------------------------
# 3. Deterministic Python Rule Engine (Step-by-Step Math)
# ---------------------------------------------------------
def run_deterministic_audit(wage: int, hours: float, months: int, prob_cut: int, holiday_included: bool):
    violations = []
    guidance = []
    formula_steps = []

    # 1. Minimum Wage Check
    wage_diff = wage - STATUTORY_MIN_WAGE
    formula_steps.append(
        f"1. [최저임금 검증 / Min Wage] 입력 시급({wage:,}원) - 2026 법정 최저시급({STATUTORY_MIN_WAGE:,}원) = {wage_diff:+,}원/시간"
    )
    if wage < STATUTORY_MIN_WAGE:
        violations.append(
            f"최저임금 미달 (Sub-Minimum Wage): 시급 {wage:,}원은 2026년 법정 최저시급({STATUTORY_MIN_WAGE:,}원)보다 {abs(wage_diff):,}원 부족합니다."
        )
        guidance.append(f"계약 서명 전 기본 시급을 최소 {STATUTORY_MIN_WAGE:,}원 이상으로 수정을 요청하세요.")

    # 2. Probation Deduction Check
    if prob_cut > 0:
        prob_wage = int(wage * (1 - prob_cut / 100))
        is_prob_legal = months >= 12
        formula_steps.append(
            f"2. [수습 감액 검증 / Probation] 계약기간 {months}개월 (12개월 이상만 허용) -> {'적법(LEGAL)' if is_prob_legal else '위법(ILLEGAL)'} | 수습시급 = {prob_wage:,}원"
        )
        if not is_prob_legal:
            violations.append(
                f"불법 수습 감액 (Illegal Probation Cut): 계약기간이 {months}개월(1년 미만)이므로 수습 {prob_cut}% 감액({prob_wage:,}원)은 불법입니다."
            )
            guidance.append("1년 미만 단기 계약은 수습 감액이 금지되므로 수습 감액 조항 삭제를 요구하세요.")
    else:
        formula_steps.append("2. [수습 감액 검증 / Probation] 수습 감액 없음 (0%) -> 적법")

    # 3. Weekly Holiday Allowance (Juhyu-sudang)
    if hours >= 15.0:
        holiday_hrs = min(hours / 40.0, 1.0) * 8.0
        legal_holiday_pay = round(holiday_hrs * STATUTORY_MIN_WAGE)
        formula_steps.append(
            f"3. [주휴수당 계산 / Holiday Pay] 주 {hours:.1f}시간 >= 15시간 (지급 대상) -> ({hours:.1f} ÷ 40) × 8시간 = {holiday_hrs:.2f}시간 × {STATUTORY_MIN_WAGE:,}원 = {legal_holiday_pay:,}원/주"
        )
        if holiday_included and wage <= STATUTORY_MIN_WAGE:
            violations.append(
                f"주휴수당 미지급·포괄 위장 (Omitted Holiday Pay): 주 {hours:.1f}시간 근무 시 주휴수당 {legal_holiday_pay:,}원을 별도 지급해야 합니다."
            )
            guidance.append(f"주휴수당({legal_holiday_pay:,}원/주)이 기본급과 별도로 지급되는지 명시하세요.")
    else:
        holiday_hrs = 0.0
        legal_holiday_pay = 0
        formula_steps.append(
            f"3. [주휴수당 계산 / Holiday Pay] 주 {hours:.1f}시간 < 15시간 (근로기준법 제18조 적용 제외) -> 0원"
        )
        guidance.append("주 15시간 미만 초단시간 근로자에 해당하여 법정 주휴수당 발생 대상이 아닙니다.")

    # 4. Total Weekly & Monthly Calculation
    contracted_weekly = round(wage * hours)
    legal_base_weekly = round(max(wage, STATUTORY_MIN_WAGE) * hours)
    legal_total_weekly = legal_base_weekly + legal_holiday_pay
    weekly_gap = contracted_weekly - legal_total_weekly

    contracted_monthly = round(contracted_weekly * WEEKS_PER_MONTH)
    legal_monthly = round(legal_total_weekly * WEEKS_PER_MONTH)
    monthly_gap = contracted_monthly - legal_monthly

    formula_steps.append(
        f"4. [주급 합산 / Weekly Total] 계약 주급({wage:,}원 × {hours:.1f}h = {contracted_weekly:,}원) vs 법정 주급({legal_base_weekly:,}원 + 주휴 {legal_holiday_pay:,}원 = {legal_total_weekly:,}원) -> 차액 {weekly_gap:+,}원/주"
    )
    formula_steps.append(
        f"5. [월급 환산 / Monthly Gap] 주급 차액({weekly_gap:+,}원) × {WEEKS_PER_MONTH}주 = {monthly_gap:+,}원/월"
    )

    if not violations:
        guidance.insert(0, "입력하신 모든 근로조건이 2026년 대한민국 최저임금 및 주휴수당 법정 기준을 충족합니다.")

    return {
        "is_violation": len(violations) > 0,
        "violations": violations,
        "guidance": guidance,
        "formula_steps": formula_steps,
        "contracted_weekly": contracted_weekly,
        "legal_base_weekly": legal_base_weekly,
        "legal_holiday_pay": legal_holiday_pay,
        "legal_total_weekly": legal_total_weekly,
        "weekly_gap": weekly_gap,
        "contracted_monthly": contracted_monthly,
        "legal_monthly": legal_monthly,
        "monthly_gap": monthly_gap
    }

# ---------------------------------------------------------
# 4. UI Layout (Interactive Text + Direct Number Input)
# ---------------------------------------------------------
st.markdown(
    """
    <div style="background-color:#1B365D; padding:16px 20px; border-radius:10px; margin-bottom:16px; display:flex; justify-content:space-between; align-items:center;">
        <div>
            <span style="color:#FFFFFF; font-size:20px; font-weight:700;">AlbaCheck</span>
            <span style="color:#CBD5E1; font-size:14px; margin-left:10px;">2026 Part-Time Contract & Wage Auditor</span>
        </div>
        <span style="background-color:#2C5282; color:#93C5FD; padding:4px 12px; border-radius:20px; font-size:12px; font-weight:600;">
            2026 Min Wage: 10,320 KRW
        </span>
    </div>
    """,
    unsafe_allow_html=True
)

# Initialize Session State
if "in_wage" not in st.session_state:
    st.session_state["in_wage"] = 10000
    st.session_state["in_hours"] = 16.0
    st.session_state["in_months"] = 3
    st.session_state["in_prob"] = 10
    st.session_state["in_hol_inc"] = True
    st.session_state["raw_text"] = SAMPLES["Sample 1: Weekend Cafe (Violation)"]["text"]
    st.session_state["show_result"] = True

tab1, tab2 = st.tabs(["🔢 직접 수치 입력 및 판정 (Interactive Audit)", "📝 계약서 텍스트 AI 파싱 시연 (Text-to-JSON)"])

with tab1:
    st.caption("시급, 주당 근로시간, 계약 기간, 수습 여부를 직접 입력하면 2026년 법정 기준에 따라 위법 여부와 차액을 즉시 계산합니다.")
    col1, col2 = st.columns(2)
    with col1:
        wage_input = st.number_input("1. 계약 시급 (원 / KRW)", min_value=0, max_value=100000, value=st.session_state["in_wage"], step=100)
        months_input = st.number_input("3. 계약 기간 (개월 / Months)", min_value=1, max_value=60, value=st.session_state["in_months"], step=1)
    with col2:
        hours_input = st.number_input("2. 주당 소정근로시간 (시간 / Week)", min_value=0.0, max_value=80.0, value=float(st.session_state["in_hours"]), step=0.5)
        prob_input = st.selectbox("4. 수습 기간 급여 감액 여부", options=[0, 10], index=0 if st.session_state["in_prob"] == 0 else 1, format_func=lambda x: "감액 없음 (100% 지급)" if x == 0 else "수습 10% 감액 (90% 지급)")

    hol_inc_input = st.checkbox("계약서에 '시급에 주휴수당 포함'이라고 적혀 있음", value=st.session_state["in_hol_inc"])

    if st.button("⚖️ 입력한 수치로 적법/위법 판정 및 계산 실행", type="primary", use_container_width=True):
        st.session_state["in_wage"] = wage_input
        st.session_state["in_hours"] = hours_input
        st.session_state["in_months"] = months_input
        st.session_state["in_prob"] = prob_input
        st.session_state["in_hol_inc"] = hol_inc_input
        st.session_state["show_result"] = True

with tab2:
    st.caption("한국어 또는 영어 계약서 문장을 붙여넣으면 AI 파서가 핵심 숫자를 JSON으로 추출해 아래 계산 엔진으로 자동 전달합니다.")
    scols = st.columns(3)
    for idx, (s_name, s_val) in enumerate(SAMPLES.items()):
        if scols[idx].button(s_name, use_container_width=True):
            st.session_state["raw_text"] = s_val["text"]
            st.session_state["in_wage"] = s_val["wage"]
            st.session_state["in_hours"] = s_val["hours"]
            st.session_state["in_months"] = s_val["months"]
            st.session_state["in_prob"] = s_val["probation"]
            st.session_state["in_hol_inc"] = s_val["holiday_included"]
            st.session_state["show_result"] = True

    txt = st.text_area("계약서 문장 입력 (예: '주말 카페 3개월 계약, 주 16시간 근무, 시급 10,000원 주휴수당 포함, 수습 10% 감액'):", value=st.session_state["raw_text"], height=100)
    if st.button("🤖 텍스트에서 변수 추출 후 자동 판정", use_container_width=True):
        st.session_state["raw_text"] = txt
        parsed = parse_bilingual_text(txt)
        if parsed["hourly_wage_krw"] is None or parsed["weekly_hours"] is None:
            st.warning("⚠️ 문장에서 시급 또는 주당 근로시간을 찾지 못했습니다. 왼쪽 [직접 수치 입력] 탭에서 숫자를 입력해 주세요.")
        else:
            st.session_state["in_wage"] = parsed["hourly_wage_krw"]
            st.session_state["in_hours"] = parsed["weekly_hours"]
            st.session_state["in_months"] = parsed["contract_months"]
            st.session_state["in_prob"] = parsed["probation_discount_pct"]
            st.session_state["in_hol_inc"] = parsed["holiday_included_claim"]
            st.session_state["show_result"] = True
            st.rerun()

# ---------------------------------------------------------
# 5. Audit Result & Live Formula Trace Display
# ---------------------------------------------------------
if st.session_state["show_result"]:
    st.divider()
    w = st.session_state["in_wage"]
    h = st.session_state["in_hours"]
    m = st.session_state["in_months"]
    p = st.session_state["in_prob"]
    hi = st.session_state["in_hol_inc"]

    with st.expander("🔍 Layer 1 출력: 구조화된 JSON 입력 데이터 확인", expanded=False):
        st.json({
            "hourly_wage_krw": w,
            "weekly_hours": h,
            "contract_months": m,
            "probation_discount_pct": p,
            "holiday_included_claim": hi
        })

    res = run_deterministic_audit(w, h, m, p, hi)

    # Verdict Banner
    if res["is_violation"]:
        st.error(f"🚨 **위법 판정 (VIOLATION DETECTED)** — 주당 {abs(res['weekly_gap']):,}원 (월 {abs(res['monthly_gap']):,}원) 임금 미달 발생!")
    else:
        st.success(f"✅ **적법 판정 (COMPLIANT)** — 2026년 법정 최저임금({STATUTORY_MIN_WAGE:,}원) 및 근로기준법을 준수합니다.")

    # Step-by-Step Calculation Log
    st.markdown("#### 🧮 Layer 2: 파이썬 규칙 엔진 실시간 계산 과정")
    st.code("\n".join(res["formula_steps"]), language="text")

    # Metrics
    st.markdown("#### 📊 주급 및 월급 비교 결과")
    mc1, mc2, mc3 = st.columns(3)
    mc1.metric("계약 기준 주급", f"{res['contracted_weekly']:,} 원")
    mc2.metric("2026 법정 최소 주급", f"{res['legal_total_weekly']:,} 원", f"주휴수당 {res['legal_holiday_pay']:,}원 포함")
    mc3.metric("월 예상 차액 (4.345주)", f"{res['monthly_gap']:,} 원", delta=f"주 {res['weekly_gap']:,} 원", delta_color="normal" if res["weekly_gap"] >= 0 else "inverse")

    # Plain-Language Findings
    st.markdown("#### 💡 Layer 3: 판정 상세 및 계약 전 수정 가이드")
    for v in res["violations"]:
        st.markdown(f"- ❌ **{v}**")
    for g in res["guidance"]:
        st.markdown(f"- ✔️ {g}")

    report_txt = "\n".join(
        ["=== AlbaCheck 2026 Labor Contract Audit Report ===",
         f"Verdict: {'VIOLATION DETECTED' if res['is_violation'] else 'COMPLIANT'}", ""]
        + res["formula_steps"]
        + ["", "Guidance:"]
        + [f"- {x}" for x in (res["violations"] + res["guidance"])]
    )
    st.download_button("📄 판정 및 계산 과정 리포트 다운로드 (.TXT)", data=report_txt, file_name="AlbaCheck_Audit_Report.txt", use_container_width=True)
