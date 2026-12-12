import json
import base64
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from hydraulics_solver import analyze_weir_hydraulics, generate_audit_docx
from svg_visualizer import render_weir_svg

st.set_page_config(
    page_title="SmartRiver Weir-Jump Analyzer | KLORCE",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CSS TÙY CHỈNH GIAO DIỆN CHUYÊN NGÀNH ---
st.markdown("""
<style>
    .block-container { padding-top: 2.8rem; padding-bottom: 1.5rem; }
    .header-banner {
        background: linear-gradient(90deg, #0F2537 0%, #1B365D 65%, #234E70 100%);
        padding: 20px 26px;
	min-height: 96px;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 14px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        color: white;
    }
    .header-left { display: flex; align-items: center; gap: 16px; }
    .brand-tag {
        font-size: 13px;
        font-weight: 700;
        color: #7DD3FC;
        letter-spacing: 0.5px;
        text-transform: uppercase;
    }
    .main-title {
        font-size: 19px;
        font-weight: 700;
        color: #FFFFFF;
        margin: 2px 0;
    }
    .sub-title { font-size: 12.5px; color: #CBD5E1; }
    .kpi-card {
        background: #F8FAFC;
        border: 1px solid #CBD5E1;
        border-radius: 8px;
        padding: 10px 14px;
        text-align: center;
    }
    .kpi-label { font-size: 12px; color: #475569; font-weight: 600; }
    .kpi-val { font-size: 21px; font-weight: 800; color: #0F172A; margin: 2px 0; }
    .kpi-sub { font-size: 11.5px; color: #64748B; }
    .sidebar-logo-box {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-radius: 8px;
        padding: 10px;
        text-align: center;
        margin-bottom: 10px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    }
</style>
""", unsafe_allow_html=True)


def find_logo_path() -> Path | None:
    """Tìm tệp logo klorce.png ở thư mục hiện tại hoặc thư mục chứa app.py."""
    candidates = [
        Path("klorce.png"),
        Path(__file__).resolve().parent / "klorce.png",
        Path("assets/klorce.png"),
        Path(__file__).resolve().parent / "assets" / "klorce.png",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def get_base64_image(p: Path | None) -> str:
    if p is not None and p.exists():
        return base64.b64encode(p.read_bytes()).decode("utf-8")
    return ""


logo_path = find_logo_path()
logo_b64 = get_base64_image(logo_path)

# --- HEADER BAR GẮN LOGO KLORCE.PNG Ở GÓC TRÁI ---
if logo_b64:
    logo_html = (
        f'<img src="data:image/png;base64,{logo_b64}" '
        f'alt="Logo KLORCE" style="height:60px; width:auto; border-radius:6px; background:white; padding:4px; box-shadow:0 2px 6px rgba(0,0,0,0.2);">'
    )
else:
    logo_html = (
        '<div style="width:60px;height:60px;border-radius:8px;background:#38BDF8;'
        'display:flex;align-items:center;justify-content:center;font-weight:800;color:#0F172A;">KLORCE</div>'
    )

st.markdown(f"""
<div class="header-banner">
    <div class="header-left">
        {logo_html}
        <div>
            <div class="brand-tag">SmartRiver.vn &nbsp;|&nbsp; Phòng Thí nghiệm trọng điểm Quốc gia về Động lực học sông biển (KLORCE)</div>
            <div class="main-title">PHÂN TÍCH CHUYỂN PHA NỐI TIẾP TIÊU NĂNG & MẤT ỔN ĐỊNH ĐẬP DÂNG</div>
            <div class="sub-title">Mô hình tổng quát hóa theo điều kiện kép (σj, Lj/Lb) – Đề tài cấp Nhà nước KC08.15/21-30</div>
        </div>
    </div>
    <div style="text-align:right; font-size:12px; color:#93C5FD;">
        <b>Weir-Jump Analyzer v2.2</b><br>Hoang Duc Vinh
    </div>
</div>
""", unsafe_allow_html=True)


# --- LOAD BENCHMARK PRESETS ---
@st.cache_data
def load_presets():
    for p in [Path("benchmark_weirs.json"), Path(__file__).resolve().parent / "benchmark_weirs.json"]:
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    return {}


presets = load_presets()

# --- SIDEBAR: THÔNG SỐ ĐẦU VÀO TỔNG QUÁT ---
with st.sidebar:
    # Hiển thị logo KLORCE ở góc trên cùng bên trái của Sidebar
    if logo_path is not None:
        st.image(str(logo_path), use_container_width=True)
    else:
        st.markdown(
            '<div class="sidebar-logo-box"><b style="color:#1B365D;">KLORCE – VAWR</b><br>'
            '<span style="font-size:11px;color:#64748B;">(Đặt tệp klorce.png cùng thư mục app.py)</span></div>',
            unsafe_allow_html=True
        )

    st.markdown("### 1. THÔNG SỐ ĐẦU VÀO TỔNG QUÁT")
    input_mode = st.radio(
        "Phương thức nhập liệu:",
        ["Chế độ Tham số (Parametric Mode)", "Chế độ Công trình (Engineering Mode)"],
        help="Chế độ Tham số nhập trực tiếp (q, T0, Lb); Chế độ Công trình tính từ cao trình thực tế."
    )

    preset_names = list(presets.keys())
    selected_preset = st.selectbox("Nạp nhanh hồ sơ (Generic / 8 Đập điển hình):", preset_names, index=0)
    cfg = presets[selected_preset]

    st.markdown("---")
    st.markdown("**A. Thủy lực & Hình học bể tiêu năng**")

    if input_mode == "Chế độ Tham số (Parametric Mode)":
        use_elev = False
        q = st.slider("Lưu lượng đơn vị xét q (m³/s.m)", 1.0, 30.0, float(cfg["q"]), 0.5)
        T0 = st.slider("Tổng cột nước năng lượng T0 (m)", 2.0, 15.0, float(cfg["T0"]), 0.1)
        sigma_j0 = st.slider("Hệ số ngập thiết kế ban đầu σj0", 1.00, 1.25, float(cfg["sigma_j0"]), 0.01)
        Z_hl0, Z_bed = 0.0, 0.0
    else:
        use_elev = True
        Q_tot = st.number_input("Lưu lượng thiết kế/kiểm tra Q (m³/s)", 10.0, 25000.0, float(cfg["q"] * 30.0), 10.0)
        Bt = st.number_input("Bề rộng thông nước tràn Bt (m)", 2.0, 600.0, 30.0, 1.0)
        q = Q_tot / Bt
        Z_tl = st.number_input("Cao trình mực nước thượng lưu Ztl (m)", 0.0, 200.0, 10.0, 0.1)
        Z_bed = st.number_input("Cao trình đáy bể tiêu năng Zđáy (m)", -10.0, 195.0, float(10.0 - cfg["T0"]), 0.1)
        Z_hl0 = st.number_input("Cao trình MNHL thiết kế Zhl,0 (m)", -10.0, 198.0, float(10.0 - cfg["T0"] + 2.8), 0.1)
        T0 = max(1.5, Z_tl - Z_bed)
        sigma_j0 = cfg["sigma_j0"]

    phi = st.slider("Hệ số lưu tốc qua tràn φ", 0.80, 0.98, float(cfg["phi"]), 0.01)
    Lb = st.slider("Chiều dài bể tiêu năng thiết kế Lb (m)", 5.0, 45.0, float(cfg["Lb"]), 0.5)

    basin_options = ["Bể đáy phẳng không mố nhám", "Bể có mố nhám / tường cuối USBR", "Tự nhập hệ số (ψb, ks)"]
    default_b_idx = 1 if cfg["psi_b"] < 0.95 else 0
    basin_type = st.selectbox("Cấu tạo thiết bị tiêu năng:", basin_options, index=default_b_idx)
    if basin_type == "Bể đáy phẳng không mố nhám":
        psi_b, ks = 1.00, 7.0
    elif basin_type == "Bể có mố nhám / tường cuối USBR":
        psi_b, ks = 0.85, 6.0
    else:
        c1, c2 = st.columns(2)
        psi_b = c1.number_input("Hệ số ψb", 0.65, 1.10, float(cfg["psi_b"]), 0.01)
        ks = c2.number_input("Hệ số ks", 4.0, 9.0, float(cfg["ks"]), 0.1)

    st.markdown("---")
    st.markdown("**B. Kịch bản hạ thấp mực nước hạ lưu**")
    dHh = st.slider(
        "Biên độ hạ thấp mực nước hạ lưu ΔHh (m)",
        min_value=-2.50,
        max_value=0.00,
        value=float(cfg["dHh_default"]),
        step=0.05
    )

    with st.expander("C. Kết cấu bản đáy & Địa chất nền (Mở rộng)", expanded=False):
        found_opts = ["Cát mịn / Cát pha", "Cát sỏi / Cuội sỏi", "Đá phong hóa / Đá gốc"]
        f_idx = found_opts.index(cfg["foundation_type"]) if cfg["foundation_type"] in found_opts else 0
        foundation_type = st.selectbox("Nhóm địa chất nền móng:", found_opts, index=f_idx)
        C_req_default = 4.0 if "Cát mịn" in foundation_type else (3.0 if "Cát sỏi" in foundation_type else 1.5)
        C_req = st.number_input("Hệ số thấm Lane cho phép [C]", 1.0, 8.0, float(C_req_default), 0.5)
        d50_mm = st.number_input("Đường kính hạt trung bình nền d50 (mm)", 0.1, 100.0, float(cfg["d50_mm"]), 0.1)
        dbt_main = st.number_input("Chiều dày bản đáy thân bể dbt,1 (m)", 0.3, 4.0, float(cfg["dbt_main"]), 0.05)
        dbt_end = st.number_input("Chiều dày bản đáy cuối bể dbt,2 (m)", 0.2, 4.0, float(cfg["dbt_end"]), 0.05)
        hck = st.number_input("Chiều sâu chân khay hạ lưu hck (m)", 0.5, 6.0, float(cfg["hck"]), 0.1)
        L_th0 = st.number_input("Tổng chiều dài đường thấm thiết kế Lth,0 (m)", 4.0, 50.0, float(cfg["L_th0"]), 0.2)
        Cp = st.slider("Hệ số cường độ mạch động áp suất Cp", 0.07, 0.11, 0.11, 0.01)

    with st.expander("D. Thử nghiệm Giải pháp Cải tạo (What-If)", expanded=False):
        mit_baffle = st.checkbox("1. Bổ sung hàng mố nhám USBR (ψb = 0.85)", value=False)
        mit_sill = st.checkbox("2. Xây ngưỡng đập phụ dâng MNHL (+0.85 m)", value=False)
        mit_cutoff = st.checkbox("3. Đóng tường cừ sâu cuối bể (+2.50 m)", value=False)

# --- ÁP DỤNG KỊCH BẢN GIẢI PHÁP NẾU ĐƯỢC CHỌN ---
eff_psi_b = 0.85 if mit_baffle else psi_b
eff_ks = 6.0 if mit_baffle else ks
eff_dHh = min(0.0, dHh + 0.85) if mit_sill else dHh
eff_hck = hck + 2.50 if mit_cutoff else hck
eff_L_th0 = L_th0 + 5.00 if mit_cutoff else L_th0

params = {
    "use_elevations": use_elev,
    "Z_hl0": Z_hl0,
    "Z_bed": Z_bed,
    "q": q,
    "T0": T0,
    "phi": phi,
    "Lb": Lb,
    "psi_b": eff_psi_b,
    "ks": eff_ks,
    "sigma_j0": sigma_j0,
    "dHh": eff_dHh,
    "foundation_type": foundation_type,
    "C_req": C_req,
    "d50_mm": d50_mm,
    "dbt_main": dbt_main,
    "dbt_end": dbt_end,
    "hck": eff_hck,
    "L_th0": eff_L_th0,
    "Cp": Cp,
    "kp": 3.2
}

res = analyze_weir_hydraulics(params)
reg = res["regime"]

# --- HÀNG KPI TỔNG HỢP ---
k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">HỆ SỐ NGẬP (σj)</div>
        <div class="kpi-val" style="color:{reg['color']};">{res['sigma_j']:.2f}</div>
        <div class="kpi-sub">Thiết kế σj0 = {res['sigma_j0']:.2f}</div>
    </div>""", unsafe_allow_html=True)
with k2:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">TỶ SỐ HÌNH HỌC (Lj/Lb)</div>
        <div class="kpi-val" style="color:{reg['color']};">{res['Lj_Lb']:.2f}</div>
        <div class="kpi-sub">Lj = {res['Lj']:.1f} m / Lb = {Lb:.1f} m</div>
    </div>""", unsafe_allow_html=True)
with k3:
    st.markdown(f"""
    <div class="kpi-card" style="background:{reg['bg']}; border-color:{reg['color']};">
        <div class="kpi-label">TRẠNG THÁI VẬN HÀNH</div>
        <div class="kpi-val" style="color:{reg['color']};">{reg['code']}</div>
        <div class="kpi-sub">{reg['name']}</div>
    </div>""", unsafe_allow_html=True)
with k4:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">LƯU TỐC CO HẸP / ĐÁY</div>
        <div class="kpi-val">{res['vc']:.2f} <span style="font-size:14px;">/ {res['v_bed']:.2f}</span></div>
        <div class="kpi-sub">m/s (Fr1 = {res['Fr1']:.2f})</div>
    </div>""", unsafe_allow_html=True)
with k5:
    scour_color = "#DC2626" if res["scour_ratio"] >= 1.0 else "#0F172A"
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">HỐ XÓI SÂN SAU (Δzs)</div>
        <div class="kpi-val" style="color:{scour_color};">{res['dzs_curr']:.2f} m</div>
        <div class="kpi-sub">Δzs/hck = {res['scour_ratio']:.2f} (hck={eff_hck:.1f}m)</div>
    </div>""", unsafe_allow_html=True)

st.write("")

# --- 5 TAB PHÂN TÍCH CHUYÊN SÂU (BỔ SUNG TAB CƠ SỞ PHƯƠNG PHÁP LUẬN) ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📐 Tab 1: Mặt cắt dọc bể tiêu năng",
    "🧭 Tab 2: Bản đồ pha vận hành (σj, Lj/Lb)",
    "🏗️ Tab 3: Kiểm tra kết cấu – Nền móng & Độ nhạy",
    "✅ Tab 4: Kiểm chứng đối chiếu & Xuất báo cáo",
    "📚 Tab 5: Cơ sở Phương pháp luận"
])


# ==============================================================================
# TAB 1: MẶT CẮT DỌC ĐỘNG BỂ TIÊU NĂNG (SVG ANIMATED)
# ==============================================================================
with tab1:
    col_opt1, col_opt2 = st.columns([3, 1])
    with col_opt2:
        animate_flow = st.checkbox("Hiệu ứng dòng chảy động", value=True)
    with col_opt1:
        st.caption("Mô phỏng vector mặt cắt dọc đập tràn thực dụng WES, bể tiêu năng hữu hạn, khối xoáy cuộn nước nhảy và xói ngầm chân khay.")

    svg_html = render_weir_svg(params, res, animate=animate_flow)
    st.markdown(svg_html, unsafe_allow_html=True)

    if res["Lj_Lb"] > 1.05:
        if res["cutoff_breached"]:
            detail_msg = (
                f"Hố xói đã vượt chân khay (Δzs/hck = {res['scour_ratio']:.2f}), "
                f"gây nguy cơ xói ngầm Lane (C = {res['C_curr']:.2f} < [C] = {res['C_req']:.1f}) "
                f"và gãy nứt bản cuối bể (Mmax/[Mu] = {res['bending_ratio']:.2f})!"
            )
        else:
            detail_msg = "Nền đá/cuội kháng xói tốt nhưng gây mài mòn mạnh bề mặt bê tông bể tiêu năng."

        st.error(
            f"**CẢNH BÁO THỦY LỰC ({reg['code']}):** Nước nhảy đã bị đẩy bật ra ngoài bể tiêu năng "
            f"(Lj/Lb = {res['Lj_Lb']:.2f} > 1,05; lưu tốc đáy cuối bể vđáy = {res['v_bed']:.2f} m/s). "
            f"{detail_msg}"
        )
    elif res["Lj_Lb"] > 0.85:
        st.warning(
            f"**LƯU Ý VẬN HÀNH ({reg['code']}):** Vùng xoáy nước nhảy đang tiến sát tường cuối bể "
            f"(Lj/Lb = {res['Lj_Lb']:.2f}). Cần theo dõi xói cục bộ ngoài ngưỡng."
        )
    else:
        st.success(
            f"**TRẠNG THÁI AN TOÀN ({reg['code']}):** Nước nhảy ngập ổn định hoàn toàn trong phạm vi bể tiêu năng "
            f"(σj = {res['sigma_j']:.2f}, Lj/Lb = {res['Lj_Lb']:.2f})."
        )


# ==============================================================================
# TAB 2: BẢN ĐỒ PHA VẬN HÀNH KÉP (SIGMA_J, LJ/LB)
# ==============================================================================
with tab2:
    dHh_sweep = np.linspace(0.0, -2.20, 45)
    traj_sigma, traj_ratio, traj_labels = [], [], []
    for d in dHh_sweep:
        p_tmp = dict(params, dHh=float(d))
        r_tmp = analyze_weir_hydraulics(p_tmp)
        traj_sigma.append(r_tmp["sigma_j"])
        traj_ratio.append(r_tmp["Lj_Lb"])
        traj_labels.append(f"ΔHh = {d:.2f} m ({r_tmp['regime']['code']})")

    fig_phase = go.Figure()

    fig_phase.add_shape(type="rect", x0=1.05, x1=1.35, y0=0.3, y1=0.85, fillcolor="rgba(16,185,129,0.18)", line_width=0)
    fig_phase.add_shape(type="rect", x0=0.95, x1=1.05, y0=0.3, y1=1.00, fillcolor="rgba(245,158,11,0.18)", line_width=0)
    fig_phase.add_shape(type="rect", x0=0.68, x1=0.95, y0=0.3, y1=1.05, fillcolor="rgba(249,115,22,0.18)", line_width=0)
    fig_phase.add_shape(type="rect", x0=0.30, x1=0.95, y0=1.05, y1=2.00, fillcolor="rgba(239,68,68,0.16)", line_width=0)
    fig_phase.add_shape(type="rect", x0=0.30, x1=0.68, y0=0.3, y1=2.00, fillcolor="rgba(220,38,38,0.18)", line_width=0)

    fig_phase.add_vline(x=1.00, line_dash="dash", line_color="#1E3A8A", annotation_text="Ngưỡng Belanger σj = 1,00")
    fig_phase.add_hline(y=1.00, line_dash="dash", line_color="#991B1B", annotation_text="Chạm tường cuối Lj/Lb = 1,00")

    fig_phase.add_trace(go.Scatter(
        x=traj_sigma, y=traj_ratio,
        mode="lines+markers",
        marker=dict(size=5, color="#1E293B"),
        line=dict(color="#0F172A", width=3),
        text=traj_labels,
        name="Quỹ đạo chuyển pha công trình đang xét"
    ))

    fig_phase.add_trace(go.Scatter(
        x=[res["sigma_j0"]], y=[res["Lj_Lb0"]],
        mode="markers+text", text=["Thiết kế (ΔHh=0)"], textposition="top center",
        marker=dict(size=13, color="#10B981", symbol="circle", line=dict(width=2, color="black")),
        name="Trạng thái Thiết kế ban đầu"
    ))
    fig_phase.add_trace(go.Scatter(
        x=[res["sigma_j"]], y=[res["Lj_Lb"]],
        mode="markers+text", text=[f"Hiện trạng ({reg['code']})"], textposition="bottom right",
        marker=dict(size=15, color="#DC2626", symbol="star", line=dict(width=1.5, color="black")),
        name="Trạng thái Hiện trạng đang xét"
    ))

    bx, by, bnames = [], [], []
    for w_name, w_cfg in presets.items():
        if "Generic" in w_name:
            continue
        wp = dict(params, q=w_cfg["q"], T0=w_cfg["T0"], phi=w_cfg["phi"], Lb=w_cfg["Lb"],
                  psi_b=w_cfg["psi_b"], ks=w_cfg["ks"], sigma_j0=w_cfg["sigma_j0"], dHh=w_cfg["dHh_default"])
        wr = analyze_weir_hydraulics(wp)
        bx.append(wr["sigma_j"])
        by.append(wr["Lj_Lb"])
        bnames.append(w_name.split("(")[0].strip())

    fig_phase.add_trace(go.Scatter(
        x=bx, y=by, mode="markers+text",
        text=bnames, textposition="top left",
        marker=dict(size=9, color="#2563EB", symbol="diamond"),
        name="08 đập điển hình bài báo KC08.15"
    ))

    fig_phase.update_layout(
        height=480,
        xaxis_title="Hệ số ngập nước nhảy σj = hh / h''",
        yaxis_title="Tỷ số hình học chiều dài nước nhảy trên chiều dài bể (Lj / Lb)",
        xaxis=dict(range=[0.32, 1.25]),
        yaxis=dict(range=[0.40, 1.85]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0)
    )
    st.plotly_chart(fig_phase, use_container_width=True)


# ==============================================================================
# TAB 3: KIỂM TRA KẾT CẤU - NỀN MÓNG & ĐỘ NHẠY
# ==============================================================================
with tab3:
    c_left, c_right = st.columns([1.15, 1.0])

    with c_left:
        st.subheader("Bảng kiểm tra trạng thái giới hạn kết cấu – nền móng")
        df_audit = pd.DataFrame([
            {
                "Trạng thái giới hạn": "1a. Chống đẩy nổi TH1 (Thấm dư tĩnh) Kđn(1)",
                "Giá trị hiện trạng": f"{res['Kdn1_main']:.2f} (cuối bể: {res['Kdn1_end']:.2f})",
                "Ngưỡng an toàn": "≥ 1,20",
                "Kết luận": "✅ ĐẠT" if res["Kdn1_main"] >= 1.20 else "❌ KHÔNG ĐẠT"
            },
            {
                "Trạng thái giới hạn": "1b. Chống đẩy nổi TH2 (+|ΔP'max|) Kđn(2)",
                "Giá trị hiện trạng": f"{res['Kdn2_main']:.2f} [Cp=0.07: {res['Kdn2_main_lowCp']:.2f}]",
                "Ngưỡng an toàn": "≥ 1,20",
                "Kết luận": "✅ ĐẠT" if res["Kdn2_main"] >= 1.20 else "🚨 MẤT ỔN ĐỊNH"
            },
            {
                "Trạng thái giới hạn": "2. Chống trượt phẳng thân đập Ktr",
                "Giá trị hiện trạng": f"{res['Ktr_curr']:.2f} (thiết kế: {res['Ktr_0']:.2f})",
                "Ngưỡng an toàn": "≥ 1,20 / 1,30",
                "Kết luận": "✅ ĐẠT" if res["Ktr_curr"] >= 1.20 else "⚠️ CẬN TRƯỢT"
            },
            {
                "Trạng thái giới hạn": "3. Ổn định thấm Lane C = Lth / ΔZ",
                "Giá trị hiện trạng": f"{res['C_curr']:.2f} (i thoát = {res['i_exit']:.2f})",
                "Ngưỡng an toàn": f"C ≥ {res['C_req']:.1f}; i < 0,92",
                "Kết luận": "✅ ĐẠT" if res["C_curr"] >= res["C_req"] else "🚨 XÓI NGẦM"
            },
            {
                "Trạng thái giới hạn": "4. Uốn công-xôn bản cuối bể Mmax / [Mu]",
                "Giá trị hiện trạng": f"{res['bending_ratio']:.2f} (lhẫng = {res['l_hang']:.2f} m)",
                "Ngưỡng an toàn": "≤ 1,00",
                "Kết luận": "✅ ĐẠT" if res["bending_ratio"] <= 1.00 else "🚨 GÃY NỨT BẢN"
            },
            {
                "Trạng thái giới hạn": "5. Chiều sâu xói Δzs (m) / Tỷ số Δzs/hck",
                "Giá trị hiện trạng": f"{res['dzs_curr']:.2f} m ({res['scour_ratio']:.2f})",
                "Ngưỡng an toàn": "Δzs/hck < 1,00",
                "Kết luận": "✅ AN TOÀN" if res["scour_ratio"] < 1.00 else "🚨 LỘ CHÂN KHAY"
            }
        ])
        st.dataframe(df_audit, use_container_width=True, hide_index=True)

    with c_right:
        st.subheader("Độ nhạy tải trọng thủy động theo ΔHh")
        sens_dHh = [0.0, -0.5, -1.0, -1.5, -2.0]
        sens_rows = []
        for s_d in sens_dHh:
            sr = analyze_weir_hydraulics(dict(params, dHh=s_d))
            sens_rows.append({
                "ΔHh (m)": f"{s_d:.2f}",
                "σj (Vùng)": f"{sr['sigma_j']:.2f} ({sr['regime']['code']})",
                "vđáy (m/s)": f"{sr['v_bed']:.2f}",
                "|ΔP'max| (kPa)": f"{sr['dP_max']:.1f} [{sr['dP_min']:.1f}]",
                "Δzs (m)": f"{sr['dzs_curr']:.2f}",
                "Kđn(2)": f"{sr['Kdn2_main']:.2f}"
            })
        st.dataframe(pd.DataFrame(sens_rows), use_container_width=True, hide_index=True)


# ==============================================================================
# TAB 4: KIỂM CHỨNG ĐỐI CHIẾU & XUẤT BÁO CÁO
# ==============================================================================
with tab4:
    col_v1, col_v2 = st.columns([1.2, 1.0])

    with col_v1:
        st.subheader("Đối chiếu sai số với kết quả công bố trong Bài báo số 2")
        st.write(
            "Bảng dưới đây tự động chạy bộ giải giải tích của WebApp trên toàn bộ 08 công trình đập dâng "
            "trong bài báo để kiểm chứng tính nhất quán của thuật toán:"
        )
        bench_list = []
        for w_name, w_cfg in presets.items():
            if "Generic" in w_name:
                continue
            wp = dict(params, q=w_cfg["q"], T0=w_cfg["T0"], phi=w_cfg["phi"], Lb=w_cfg["Lb"],
                      psi_b=w_cfg["psi_b"], ks=w_cfg["ks"], sigma_j0=w_cfg["sigma_j0"],
                      dHh=w_cfg["dHh_default"], foundation_type=w_cfg["foundation_type"],
                      d50_mm=w_cfg["d50_mm"], hck=w_cfg["hck"], L_th0=w_cfg["L_th0"], C_req=w_cfg["C_req"])
            wr = analyze_weir_hydraulics(wp)
            measured_txt = f" (Đo: {w_cfg['ds_measured']})" if w_cfg["ds_measured"] else ""
            bench_list.append({
                "Công trình": w_name.split("(")[0].strip(),
                "vc (m/s)": f"{wr['vc']:.2f}",
                "Fr1": f"{wr['Fr1']:.2f}",
                "σj hiện trạng": f"{wr['sigma_j']:.2f}",
                "Tỷ số Lj/Lb": f"{wr['Lj_Lb']:.2f}",
                "Vùng trạng thái": wr["regime"]["code"],
                "ds ước tính / đo (m)": f"{wr['ds_curr']:.2f}{measured_txt}"
            })
        st.dataframe(pd.DataFrame(bench_list), use_container_width=True, hide_index=True)

    with col_v2:
        st.subheader("Xuất hồ sơ & Phiếu kiểm tra công trình")
        st.info(
            "Tải xuống phiếu kiểm tra kỹ thuật định dạng Word (.docx) hoặc bộ tham số đầu vào (.json) "
            "của công trình đang mô phỏng để lưu trữ hoặc chèn trực tiếp vào thuyết minh thiết kế."
        )

        docx_bytes = generate_audit_docx(selected_preset, params, res)
        st.download_button(
            label="📄 Tải Phiếu Kiểm Tra Kỹ Thuật (.docx)",
            data=docx_bytes,
            file_name="Phieu_Kiem_Tra_Tieu_Nang_Dap_Dang.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True
        )

        json_str = json.dumps(params, indent=2, ensure_ascii=False)
        st.download_button(
            label="💾 Xuất Bộ Thông Số Cấu Hình (.json)",
            data=json_str.encode("utf-8"),
            file_name="weir_parameters.json",
            mime="application/json",
            use_container_width=True
        )


# ==============================================================================
# TAB 5: CƠ SỞ PHƯƠNG PHÁP LUẬN & HỆ PHƯƠNG TRÌNH GIẢI TÍCH
# ==============================================================================
with tab5:
    st.subheader("Cơ sở Phương pháp luận & Hệ phương trình giải tích (Bài báo 2 – KC08.15/21-30)")
    st.markdown(
        "Mô hình tính toán trong ứng dụng được xây dựng trên khung giải tích ba bước liên hoàn: "
        "**(1) Chuyển pha chế độ nối tiếp tiêu năng trong bể hữu hạn** $\\rightarrow$ "
        "**(2) Tải trọng mạch động áp suất & xói cục bộ** $\\rightarrow$ "
        "**(3) Kiểm tra trạng thái giới hạn kết cấu – nền móng**."
    )

    m_col1, m_col2 = st.columns(2)

    with m_col1:
        st.markdown("#### 1. Hệ phương trình thủy lực nối tiếp tiêu năng")
        st.markdown("**a) Lưu tốc mặt cắt co hẹp $c\\text{–}c$, số Froude và độ sâu liên hiệp:**")
        st.latex(r"v_c = \varphi \sqrt{2g(T_0 - h_c)}, \qquad h_c = \frac{q}{v_c}, \qquad Fr_1 = \frac{v_c}{\sqrt{g h_c}} \qquad (1)")
        st.latex(r"h'' = \frac{h_c}{2}\left(\sqrt{1 + 8Fr_1^2} - 1\right), \qquad \sigma_j = \frac{h_h}{h''} = \frac{h_{h0} - |\Delta H_h|}{h''} \qquad (2)")
        st.markdown(
            "- $q = Q/B_t$: lưu lượng đơn vị xét ($\\text{m}^3/\\text{s}\\cdot\\text{m}$); $T_0$: tổng cột nước năng lượng thượng lưu so với đáy bể ($\\text{m}$).\n"
            "- $\\varphi = 0,85\\text{–}0,95$: hệ số lưu tốc qua mặt tràn; $h_{h0}, h_h$: độ sâu đệm nước hạ lưu thiết kế và hiện trạng ($\\text{m}$).\n"
            "- $\\sigma_j = 1,00$: ngưỡng động lượng lý thuyết Belanger phân tách nước nhảy ngập và nước nhảy phóng xa."
        )

        st.markdown("**b) Tỷ số hình học nước nhảy trong bể có chiều dài hữu hạn $L_b$:**")
        st.latex(r"L_r = 5,5(h'' - h_c), \qquad L_j = \psi_b L_r + x_j, \qquad x_j = k_s \max(0, h'' - h_h) \qquad (3)")
        st.markdown(
            "- $L_r$: chiều dài vùng cuộn xoáy chuẩn; $x_j$: đoạn dịch chuyển chân nước nhảy về hạ lưu khi $\\sigma_j < 1,00$.\n"
            "- $\\psi_b$: hệ số chiết giảm chiều dài cuộn xoáy ($\\psi_b = 1,00$ cho bể đáy phẳng; $\\psi_b \\approx 0,85$ cho bể mố nhám USBR).\n"
            "- $k_s$: hệ số dịch chuyển chân nhảy ($k_s \\approx 7,0$ trên bể đáy phẳng; $k_s \\approx 6,0$ trên bể có mố nhám và tường cuối)."
        )

    with m_col2:
        st.markdown("#### 2. Tải trọng thủy động, Xói cục bộ & Ổn định kết cấu")
        st.markdown("**a) Mạch động áp suất đáy & Kiểm tra chống đẩy nổi bản đáy:**")
        st.latex(r"P'_{\text{rms}} = C_p \left(\frac{\rho v_c^2}{2}\right), \qquad |\Delta P'_{\max}| = k_p P'_{\text{rms}} \qquad (4)")
        st.latex(r"K_{\text{đn}}(1) = \frac{(\gamma_{bt} - \gamma_w) d_{bt}}{W_{\text{uplift}}}, \qquad K_{\text{đn}}(2) = \frac{(\gamma_{bt} - \gamma_w) d_{bt}}{W_{\text{uplift}} + |\Delta P'_{\max}|} \ge [K_{\text{đn}}] \qquad (5)")
        st.markdown(
            "- $C_p = 0,07\\text{–}0,11$ (Toso & Bowers; Fiorotto & Rinaldo); $k_p = 3,0\\text{–}3,5$ ứng với xác suất vượt $0,1\\text{–}0,3\\%$.\n"
            "- $W_{\\text{uplift}}$: áp lực thấm dư tĩnh đáy bản; $K_{\\text{đn}}(2)$: tổ hợp bảo thủ xét thêm xung áp suất động lực học cực đại ước tính."
        )

        st.markdown("**b) Hố xói cục bộ (TCVN 9160:2012), Thấm Lane, Trượt phẳng & Uốn công-xôn:**")
        st.latex(r"d_s = K_x \frac{q^\alpha \Delta Z^\beta}{d_{50}^\gamma}, \qquad \Delta z_s = d_s - h_{0,hl} \qquad (6)")
        st.latex(r"C = \frac{\sum L_{\text{ng}}/3 + \sum L_{\text{đ}}}{\Delta Z_{\max}} \ge [C], \quad K_{\text{tr}} = \frac{f(G - W_{u,\text{đập}}) + c A_{\text{đáy}}}{P_w}, \quad M_{\max} = \frac{p_u l_{\text{hẫng}}^2}{2} \le [M_u] \qquad (7)")
        st.markdown(
            "- Khi hố xói vượt đáy chân khay hạ lưu ($\\Delta z_s / h_{ck} \\ge 1,0$), đoạn thấm thẳng đứng $2h_{ck}$ bị triệt tiêu, kéo giảm hệ số Lane $C < [C]$ và tạo khoang hẫng hàm ếch dài $l_{\\text{hẫng}}$ gây nứt gãy bản cuối bể."
        )

    st.markdown("---")
    st.markdown("#### 3. Ma trận phân định 04 vùng trạng thái vận hành theo điều kiện kép $(\\sigma_j, L_j/L_b)$")
    df_regimes = pd.DataFrame([
        {
            "Vùng trạng thái": "Vùng I: Nước nhảy ngập",
            "Điều kiện kép (σj, Lj/Lb)": "σj ≥ 1,05; Lj/Lb ≤ 0,85",
            "Đặc điểm thủy lực trong bể": "Chân nhảy bám sát mặt cắt c–c (xj = 0); vùng xoáy nằm trọn trong bể.",
            "Hệ quả xói & Ổn định nền móng": "vđáy = 1,6–2,2 m/s (≤ [vcp]); Δzs/hck < 0,70; C ≥ 1,15[C]; công trình ổn định."
        },
        {
            "Vùng trạng thái": "Vùng II: Sát cuối bể",
            "Điều kiện kép (σj, Lj/Lb)": "σj = 0,95–1,04; Lj/Lb = 0,85–1,00",
            "Đặc điểm thủy lực trong bể": "Vượt ngưỡng Belanger (1,00); đuôi vùng xoáy tiến sát tường cuối bể.",
            "Hệ quả xói & Ổn định nền móng": "vđáy = 3,0–4,5 m/s; Δzs/hck = 0,70–1,10; bắt đầu xê dịch đá hộ chân ngoài ngưỡng."
        },
        {
            "Vùng trạng thái": "Vùng III: Nhảy thứ cấp / Phóng xa",
            "Điều kiện kép (σj, Lj/Lb)": "σj = 0,68–0,94 (IIIa: ≤ 1,05; IIIb: > 1,05)",
            "Đặc điểm thủy lực trong bể": "IIIa: nhảy thứ cấp qua tường cuối (bể mố nhám); IIIb: phóng xa khỏi bể ngắn.",
            "Hệ quả xói & Ổn định nền móng": "Nền đá: C >> [C]; nền cát (IIIb): Δzs/hck = 1,10–2,00, lộ đáy chân khay, giảm C < [C]."
        },
        {
            "Vùng trạng thái": "Vùng IV: Dòng xiết kéo dài",
            "Điều kiện kép (σj, Lj/Lb)": "σj < 0,68; Lj/Lb > 1,20",
            "Đặc điểm thủy lực trong bể": "Đệm nước hạ lưu quá mỏng; tia siêu tới hạn bám đáy phóng dài qua bể.",
            "Hệ quả xói & Ổn định nền móng": "vđáy = 7,1–10,2 m/s; nền cát mất chân khay (Δzs/hck = 1,65–3,10), tạo hàm ếch gãy sập bản đáy."
        }
    ])
    st.dataframe(df_regimes, use_container_width=True, hide_index=True)

    st.info(
        "**Tài liệu tham khảo cơ sở:** [10] Chen S. H. (2015), *Hydraulic Structures*, Springer; "
        "[11] Chow V. T. (1959), *Open-Channel Hydraulics*, McGraw-Hill; "
        "[12] TCVN 9160:2012 & QCVN 04-05:2022/BNNPTNT; "
        "[13] Toso & Bowers (1988), *J. Hydraul. Eng.*, 114(8); "
        "[14] Fiorotto & Rinaldo (1992), *J. Hydraul. Eng.*, 118(4); "
        "[15] Lane E. W. (1935), *Trans. ASCE*, 100(1)."
    )
