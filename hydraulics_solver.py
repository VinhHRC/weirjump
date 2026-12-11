import io
import numpy as np
from scipy.optimize import brentq
import docx
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

G = 9.81
RHO_W = 1000.0
GAMMA_W = 9.81  # kN/m3


def solve_contracted_depth(q: float, T0: float, phi: float) -> tuple[float, float, float]:
    """
    Giải phương trình (1): vc = phi * sqrt(2g * (T0 - hc)), hc = q / vc.
    Tìm nghiệm dòng chảy xiết hc < h_critical.
    """
    if q <= 0 or T0 <= 0:
        return 0.1, 1.0, 1.0

    h_crit = ((q / phi) ** 2 / G) ** (1.0 / 3.0)
    T0_eff = max(T0, 1.55 * h_crit)

    def f(hc):
        return (q / hc) - phi * np.sqrt(max(1e-9, 2.0 * G * (T0_eff - hc)))

    hc = brentq(f, 1e-4, h_crit * 0.999)
    vc = q / hc
    Fr1 = vc / np.sqrt(G * hc)
    return float(hc), float(vc), float(Fr1)


def classify_regime(sigma_j: float, Lj_Lb: float) -> dict:
    """
    Phân định 4 vùng trạng thái vận hành theo điều kiện kép (sigma_j, Lj/Lb) - Bảng 1 bài báo.
    """
    if sigma_j >= 1.05 and Lj_Lb <= 0.85:
        return {
            "code": "VÙNG I",
            "name": "Nước nhảy ngập ổn định",
            "color": "#10B981",
            "bg": "rgba(16, 185, 129, 0.15)",
            "desc": "Chân nhảy bám sát mặt cắt c–c (xj = 0); vùng xoáy nằm trọn trong bể."
        }
    elif sigma_j >= 0.95 and Lj_Lb <= 1.00:
        return {
            "code": "VÙNG II",
            "name": "Nước nhảy dịch chuyển sát cuối bể",
            "color": "#F59E0B",
            "bg": "rgba(245, 158, 11, 0.15)",
            "desc": "Vượt ngưỡng Belanger (1,00); đuôi vùng xoáy tiến sát tường cuối bể."
        }
    elif sigma_j >= 0.68 and Lj_Lb <= 1.05:
        return {
            "code": "VÙNG IIIa",
            "name": "Nhảy thứ cấp qua tường cuối bể",
            "color": "#F97316",
            "bg": "rgba(249, 115, 22, 0.15)",
            "desc": "Nhảy thứ cấp qua ngưỡng cuối bể; mố nhám vẫn giữ được phần lớn xoáy."
        }
    elif sigma_j >= 0.68 and Lj_Lb > 1.05:
        return {
            "code": "VÙNG IIIb",
            "name": "Nước nhảy phóng xa khỏi bể",
            "color": "#EF4444",
            "bg": "rgba(239, 68, 68, 0.16)",
            "desc": "Vùng xoáy cuộn bị đẩy bật qua tường cuối; bắt đầu xói mạnh sân sau."
        }
    else:
        return {
            "code": "VÙNG IV",
            "name": "Dòng xiết phóng xa kéo dài (Sweep-out)",
            "color": "#DC2626",
            "bg": "rgba(220, 38, 38, 0.20)",
            "desc": "Đệm nước hạ lưu quá mỏng; tia siêu tới hạn bám đáy phóng dài qua bể."
        }


def analyze_weir_hydraulics(params: dict) -> dict:
    """
    Tính toán toàn diện thủy lực tiêu năng, xói cục bộ và ổn định kết cấu - nền móng.
    """
    q = params["q"]
    T0 = params["T0"]
    phi = params["phi"]
    Lb = params["Lb"]
    psi_b = params["psi_b"]
    ks = params["ks"]
    dHh = params["dHh"]
    is_baffled = (psi_b < 0.95)

    # 1. Trạng thái thiết kế ban đầu (dHh = 0)
    hc0, vc0, Fr1_0 = solve_contracted_depth(q, T0, phi)
    h2_0 = 0.5 * hc0 * (np.sqrt(1.0 + 8.0 * Fr1_0**2) - 1.0)

    if params.get("use_elevations", False):
        hh0 = max(0.2, params["Z_hl0"] - params["Z_bed"])
        sigma_j0 = hh0 / h2_0
    else:
        sigma_j0 = params["sigma_j0"]
        hh0 = sigma_j0 * h2_0

    Lr0 = 5.5 * (h2_0 - hc0)
    xj0 = ks * max(0.0, h2_0 - hh0)
    Lj0 = psi_b * Lr0 + xj0
    Lj_Lb0 = Lj0 / Lb
    v_bed0 = (0.56 if is_baffled else 0.88) * vc0 * (1.0 / max(1.0, sigma_j0))

    # 2. Trạng thái hiện trạng khi mực nước hạ lưu hạ thấp một lượng |dHh|
    T0_curr = T0 + 0.35 * abs(dHh)
    hc, vc, Fr1 = solve_contracted_depth(q, T0_curr, phi)
    h2 = 0.5 * hc * (np.sqrt(1.0 + 8.0 * Fr1**2) - 1.0)

    hh = max(0.15, hh0 - abs(dHh))
    sigma_j = hh / h2

    # Công thức (3): Lr, xj, Lj
    Lr = 5.5 * (h2 - hc)
    xj = ks * max(0.0, h2 - hh)
    Lj = psi_b * Lr + xj
    Lj_Lb = Lj / Lb

    # Lưu tốc sát đáy cuối bể (Mục 2.3)
    k_bed = 0.55 if is_baffled else 0.88
    v_bed = k_bed * vc if sigma_j < 1.0 else (0.56 if is_baffled else 0.88) * vc * 0.35

    # 3. Mạch động áp suất cực đại ước tính - Công thức (4)
    Cp = params.get("Cp", 0.11)
    kp = params.get("kp", 3.2)
    P_rms = Cp * (RHO_W * vc**2 / 2.0) / 1000.0
    dP_max = kp * P_rms
    dP_min = kp * (0.07 * (RHO_W * vc**2 / 2.0) / 1000.0)

    # 4. Hố xói cục bộ Veronese - Schoklitsch - Công thức (6)
    d50_m = max(0.0001, params.get("d50_mm", 0.35) / 1000.0)
    Kx = params.get("Kx", 1.65)
    dZ_design = max(0.5, T0 - hh0)
    dZ_curr = dZ_design + abs(dHh)

    ds_0 = Kx * (q**0.60) * (dZ_design**0.22) / (d50_m**0.20)
    ds_curr = Kx * (q**0.60) * (dZ_curr**0.22) / (d50_m**0.20)
    if is_baffled and Lj_Lb <= 1.0:
        ds_curr *= 0.65

    dzs_0 = max(0.0, ds_0 - hh0)
    dzs_curr = max(0.0, ds_curr - hh)
    hck = params.get("hck", 1.80)
    scour_ratio = dzs_curr / hck

    # 5. Kiểm toán ổn định chống đẩy nổi bản đáy - Công thức (5)
    gamma_bt = params.get("gamma_bt", 23.56)
    dbt_main = params.get("dbt_main", 0.80)
    dbt_end = params.get("dbt_end", 0.40)

    W_resist_main = (gamma_bt - GAMMA_W) * dbt_main
    W_resist_end = (gamma_bt - GAMMA_W) * dbt_end

    W_uplift0 = params.get("W_uplift0", 0.26 * GAMMA_W * dZ_design)
    W_uplift_curr = W_uplift0 * (dZ_curr / dZ_design)

    Kdn1_main = W_resist_main / max(0.1, W_uplift_curr)
    Kdn1_end = W_resist_end / max(0.1, W_uplift_curr)
    Kdn2_main = W_resist_main / max(0.1, W_uplift_curr + dP_max)
    Kdn2_main_lowCp = W_resist_main / max(0.1, W_uplift_curr + dP_min)

    # 6. Ổn định thấm Lane & Uốn công-xôn - Công thức (7)
    L_th0 = params.get("L_th0", 13.17)
    C_req = params.get("C_req", 4.0)
    C0 = L_th0 / dZ_design

    cutoff_breached = (scour_ratio >= 1.0) and ("Đá" not in params.get("foundation_type", ""))
    L_th_curr = max(2.0, L_th0 - (2.0 * hck if cutoff_breached else 0.0))
    C_curr = L_th_curr / dZ_curr
    i_exit = dZ_curr / max(1.0, 0.45 * L_th_curr)
    i_cr = 0.92

    Ktr_0 = 1.42 if "Cát" in params.get("foundation_type", "") else 2.15
    contact_loss = 0.18 if cutoff_breached else 0.03
    Ktr_curr = Ktr_0 * (1.0 - contact_loss) * (dZ_design / dZ_curr) ** 0.35

    l_hang = min(3.0, 1.3 * (dzs_curr - hck)) if cutoff_breached else 0.0
    Mu_allow = params.get("Mu_allow", 20.0)
    pu_net = max(0.0, (W_uplift_curr + 0.5 * dP_max) - W_resist_end) if cutoff_breached else 0.0
    M_max = 0.5 * pu_net * (l_hang ** 2)
    bending_ratio = M_max / max(1.0, Mu_allow)

    regime = classify_regime(sigma_j, Lj_Lb)

    return {
        "hc0": hc0, "vc0": vc0, "Fr1_0": Fr1_0, "h2_0": h2_0, "hh0": hh0,
        "sigma_j0": sigma_j0, "Lj0": Lj0, "Lj_Lb0": Lj_Lb0, "v_bed0": v_bed0,
        "hc": hc, "vc": vc, "Fr1": Fr1, "h2": h2, "hh": hh,
        "sigma_j": sigma_j, "Lr": Lr, "xj": xj, "Lj": Lj, "Lj_Lb": Lj_Lb,
        "v_bed": v_bed, "P_rms": P_rms, "dP_max": dP_max, "dP_min": dP_min,
        "ds_0": ds_0, "ds_curr": ds_curr, "dzs_0": dzs_0, "dzs_curr": dzs_curr,
        "scour_ratio": scour_ratio, "cutoff_breached": cutoff_breached,
        "W_uplift_curr": W_uplift_curr, "Kdn1_main": Kdn1_main, "Kdn1_end": Kdn1_end,
        "Kdn2_main": Kdn2_main, "Kdn2_main_lowCp": Kdn2_main_lowCp,
        "C0": C0, "C_curr": C_curr, "C_req": C_req, "i_exit": i_exit, "i_cr": i_cr,
        "Ktr_0": Ktr_0, "Ktr_curr": Ktr_curr,
        "l_hang": l_hang, "M_max": M_max, "Mu_allow": Mu_allow, "bending_ratio": bending_ratio,
        "regime": regime, "dZ_design": dZ_design, "dZ_curr": dZ_curr
    }


def generate_audit_docx(weir_name: str, params: dict, res: dict) -> bytes:
    """
    Xuất phiếu kiểm toán kỹ thuật định dạng Word (.docx) theo cấu trúc Bài báo 2 KC08.15/21-30.
    """
    doc = docx.Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(11.5)

    p0 = doc.add_paragraph()
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r0 = p0.add_run("PHÒNG THÍ NGHIỆM TRỌNG ĐIỂM QUỐC GIA VỀ ĐỘNG LỰC HỌC SÔNG BIỂN\n")
    r0.bold = True
    r0.font.size = Pt(11)
    r1 = p0.add_run("PHIẾU KIỂM TOÁN CHUYỂN PHA TIÊU NĂNG & ỔN ĐỊNH KẾT CẤU ĐẬP DÂNG\n")
    r1.bold = True
    r1.font.size = Pt(13)
    r1.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
    r2 = p0.add_run(f"Công trình phân tích: {weir_name} | Kịch bản hạ thấp hạ lưu: ΔHh = {params['dHh']:.2f} m")
    r2.italic = True

    doc.add_paragraph(
        f"1. Kết quả phân vùng trạng thái thủy lực: {res['regime']['code']} – {res['regime']['name']}.\n"
        f"   • Hệ số ngập nước nhảy: σj = {res['sigma_j']:.2f} (thiết kế σj0 = {res['sigma_j0']:.2f})\n"
        f"   • Tỷ số hình học bể: Lj/Lb = {res['Lj_Lb']:.2f} (Lj = {res['Lj']:.2f} m / Lb = {params['Lb']:.1f} m)\n"
        f"   • Lưu tốc co hẹp vc = {res['vc']:.2f} m/s (Fr1 = {res['Fr1']:.2f}); Lưu tốc đáy cuối bể vđáy = {res['v_bed']:.2f} m/s\n"
        f"   • Biên độ dao động áp suất cực đại ước tính: |ΔP'max| = {res['dP_max']:.1f} kPa [Cp=0,07: {res['dP_min']:.1f} kPa]"
    )

    doc.add_paragraph("2. Bảng tổng hợp kiểm toán trạng thái giới hạn kết cấu – nền móng:")
    rows = [
        ["Chỉ tiêu kiểm toán", "Thiết kế", "Hiện trạng", "Ngưỡng cho phép", "Đánh giá"],
        ["Hệ số ngập σj / Tỷ số Lj/Lb", f"{res['sigma_j0']:.2f} / {res['Lj_Lb0']:.2f}", f"{res['sigma_j']:.2f} / {res['Lj_Lb']:.2f}", "σj ≥ 1,05; Lj/Lb ≤ 0,85", res['regime']['code']],
        ["Chống đẩy nổi TH1 (Thấm dư tĩnh) Kđn(1)", "—", f"{res['Kdn1_main']:.2f} (cuối bể: {res['Kdn1_end']:.2f})", "≥ 1,20", "ĐẠT" if res['Kdn1_main'] >= 1.2 else "KHÔNG ĐẠT"],
        ["Chống đẩy nổi TH2 (+|ΔP'max|) Kđn(2)", "—", f"{res['Kdn2_main']:.2f} [{res['Kdn2_main_lowCp']:.2f}]", "≥ 1,20", "ĐẠT" if res['Kdn2_main'] >= 1.2 else "MẤT ỔN ĐỊNH"],
        ["Hệ số ổn định thấm Lane C", f"{res['C0']:.2f}", f"{res['C_curr']:.2f} (i = {res['i_exit']:.2f})", f"C ≥ {res['C_req']:.1f}; i < 0,92", "ĐẠT" if res['C_curr'] >= res['C_req'] else "XÓI NGẦM"],
        ["Chống trượt phẳng thân đập Ktr", f"{res['Ktr_0']:.2f}", f"{res['Ktr_curr']:.2f}", "≥ 1,20 / 1,30", "ĐẠT" if res['Ktr_curr'] >= 1.2 else "CẬN TRƯỢT"],
        ["Chiều sâu xói Δzs (m) / Tỷ số Δzs/hck", f"{res['dzs_0']:.2f} m", f"{res['dzs_curr']:.2f} m ({res['scour_ratio']:.2f})", "Δzs/hck < 1,00", "AN TOÀN" if res['scour_ratio'] < 1.0 else "LỘ CHÂN KHAY"]
    ]

    tbl = doc.add_table(rows=len(rows), cols=5)
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r_i, row in enumerate(rows):
        for c_i, val in enumerate(row):
            cell = tbl.rows[r_i].cells[c_i]
            p = cell.paragraphs[0]
            run = p.add_run(val)
            run.font.name = "Times New Roman"
            run.font.size = Pt(10)
            if r_i == 0:
                run.bold = True

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()
