import numpy as np


def render_weir_svg(params: dict, res: dict, animate: bool = True) -> str:
    """
    Sinh đồ họa vector SVG động nghệ thuật kỹ thuật cao (kiểu minh họa thủy lực chuyên ngành)
    cho WebApp: mặt tràn WES có vân bê tông, dòng chảy chuyển sắc mượt từ tia xanh sang
    cuộn xoáy nước nhảy hữu cơ nhiều tầng bọt khí, giọt bắn tung tóe, mũi tên tuần hoàn,
    hố xói cơ học và khoang hàm ếch rỗng cát dưới đáy bể.
    """
    W, H = 1060, 440
    bed_y = 292.0  # Cao độ mặt trên bản đáy bể tiêu năng (px)

    Lb = float(params["Lb"])
    T0 = float(params["T0"])
    hh0 = float(res["hh0"])
    hh = float(res["hh"])
    hc = float(res["hc"])
    xj = float(res["xj"])
    Lj = float(res["Lj"])
    Lj_Lb = float(res["Lj_Lb"])
    dzs = float(res["dzs_curr"])
    hck = float(params["hck"])
    dbt_main = float(params["dbt_main"])
    dbt_end = float(params["dbt_end"])
    l_hang = float(res["l_hang"])
    cutoff_breached = bool(res["cutoff_breached"])
    is_baffled = float(params["psi_b"]) < 0.95
    is_rock = "Đá" in params.get("foundation_type", "")

    # Hệ số quy đổi mét -> pixel tự động cân đối theo mọi kích thước đập
    px_per_m_x = min(20.0, max(12.0, 385.0 / max(12.0, Lb)))
    max_h_up = max(T0, hh0 + 1.0, 5.5)
    px_per_m_y = min(28.0, max(16.5, 175.0 / max(4.5, max_h_up)))

    x_left_edge = 16.0
    x_weir_up = 132.0
    x_crest = 168.0
    x_toe = 268.0  # Mặt cắt co hẹp c-c (x = 0 m)
    x_basin_end = x_toe + Lb * px_per_m_x
    x_sill_outer = x_basin_end + 14.0
    x_right_edge = 1044.0

    crest_h_m = max(3.2, T0 * 0.72)
    y_crest = bed_y - crest_h_m * px_per_m_y
    y_T0 = bed_y - T0 * px_per_m_y
    y_hh0 = bed_y - hh0 * px_per_m_y
    y_hh = bed_y - hh * px_per_m_y
    y_hc = bed_y - max(0.26, hc) * px_per_m_y

    # Chiều dày kết cấu (px)
    t_main_px = max(13.0, min(26.0, dbt_main * px_per_m_y * 0.85))
    t_end_px = max(10.0, min(26.0, dbt_end * px_per_m_y * 0.85))
    hck_px = max(28.0, min(64.0, hck * px_per_m_y * 0.95))
    sill_h_px = max(14.0, min(26.0, 0.75 * px_per_m_y))
    sill_top_y = bed_y - sill_h_px

    # Tọa độ chân nước nhảy & chiều dài nước nhảy
    x_jump_start = min(x_basin_end + 10.0, x_toe + xj * px_per_m_x)
    x_jump_end = min(x_right_edge - 125.0, x_toe + Lj * px_per_m_x)
    if x_jump_end - x_jump_start < 110.0:
        x_jump_end = x_jump_start + 110.0

    # Hố xói cục bộ (kẹp trần hiển thị để nhãn chữ luôn nằm trọn trong khung)
    scour_depth_px = min(92.0, max(14.0, dzs * min(px_per_m_y * 0.85, 13.5)))
    x_scour_end = min(x_right_edge - 95.0, x_sill_outer + 150.0)
    y_scour_bot = bed_y + scour_depth_px

    # Bảng màu nghệ thuật thủy lực theo phân vùng trạng thái (Vùng I -> IV)
    if Lj_Lb <= 0.85 and res["sigma_j"] >= 1.05:
        # Vùng I: Xanh ngọc bảo hòa quyện bọt trắng
        c_deep = "#0D9488"
        c_mid = "#34D399"
        c_light = "#A7F3D0"
        c_foam = "#ECFDF5"
        c_stroke = "#0F766E"
        c_arrow = "#065F46"
        jump_label = "Nước nhảy ngập ổn định trong bể"
        jump_sub = f"(Submerged Jump | σj = {res['sigma_j']:.2f}, Lj/Lb = {Lj_Lb:.2f})"
    elif Lj_Lb <= 1.05:
        # Vùng II - IIIa: Hổ phách / Cam vàng chuyển tiếp
        c_deep = "#D97706"
        c_mid = "#F59E0B"
        c_light = "#FDE68A"
        c_foam = "#FFFBEB"
        c_stroke = "#B45309"
        c_arrow = "#92400E"
        jump_label = "Nước nhảy dịch sát / tràn ngưỡng cuối"
        jump_sub = f"(Transitional Jump | σj = {res['sigma_j']:.2f}, Lj/Lb = {Lj_Lb:.2f})"
    else:
        # Vùng IIIb - IV: Đỏ san hô / Cam đào giống hình minh họa chuẩn
        c_deep = "#D9534F"
        c_mid = "#E87A64"
        c_light = "#F7B9A1"
        c_foam = "#FFF5F0"
        c_stroke = "#B84A39"
        c_arrow = "#991B1B"
        jump_label = "Nước nhảy bị đẩy ra ngoài bể"
        jump_sub = f"(Jump Sweep-out | σj = {res['sigma_j']:.2f}, Lj/Lb = {Lj_Lb:.2f})"

    soil_bg = "#CBD5E1" if is_rock else "#EAD9BC"
    hatch_stroke = "#64748B" if is_rock else "#C2AA83"

    # 1. KHỐI NƯỚC THƯỢNG LƯU & TIA SIÊU TỚI HẠN CHUYỂN TIẾP MƯỢT SANG CHÂN NHẢY
    x_blend_end = min(x_basin_end - 10.0, x_jump_start + 42.0)
    mid_super_x = 0.5 * (x_toe + x_jump_start)
    super_water_path = (
        f"M {x_left_edge},{y_T0:.1f} "
        f"L {x_crest - 14},{y_T0:.1f} "
        f"C {x_crest + 26},{y_T0:.1f} {x_toe - 30},{y_hc - 6:.1f} {x_toe},{y_hc:.1f} "
        f"Q {mid_super_x:.1f},{y_hc - 4:.1f} {x_jump_start:.1f},{y_hc:.1f} "
        f"L {x_blend_end:.1f},{y_hc + 2:.1f} "
        f"L {x_blend_end:.1f},{bed_y:.1f} "
        f"L {x_toe:.1f},{bed_y:.1f} "
        f"C {x_toe - 38},{bed_y:.1f} {x_crest + 18},{y_crest:.1f} {x_crest},{y_crest:.1f} "
        f"L {x_weir_up},{y_crest:.1f} L {x_weir_up},{bed_y:.1f} L {x_left_edge},{bed_y:.1f} Z"
    )

    # Đường viền mặt thoáng thượng lưu & tia siêu tới hạn
    super_top_line = (
        f"M {x_left_edge},{y_T0:.1f} "
        f"L {x_crest - 14},{y_T0:.1f} "
        f"C {x_crest + 26},{y_T0:.1f} {x_toe - 30},{y_hc - 6:.1f} {x_toe},{y_hc:.1f} "
        f"Q {mid_super_x:.1f},{y_hc - 4:.1f} {x_jump_start + 4:.1f},{y_hc:.1f}"
    )

    # 2. HÌNH DÁNG NƯỚC NHẢY HỮU CƠ NHIỀU LỚP SÓNG CUỘN & GIỌT BẮN (ORGANIC ROLLER)
    if Lj_Lb > 1.02:
        # CHẾ ĐỘ PHÓNG XA QUA TƯỜNG CUỐI BỂ (SWEEP-OUT)
        # Chân sóng cuộn cong móc tại x_jump_start, dâng cao vượt MNHL thiết kế, vồng qua tường cuối và đổ xuống hạ lưu
        x0 = x_jump_start
        y0 = y_hc
        peak_y = min(y_hh0 - 22.0, sill_top_y - max(42.0, hc * px_per_m_y * 2.4))
        peak_y = max(38.0, peak_y)

        # Các điểm điều khiển dọc theo bể đến tường cuối
        span_in = max(70.0, x_basin_end - x0)
        c1x, c1y = x0 + 0.14 * span_in, y0 - 24.0   # Mũi sóng cuộn đầu tiên
        c2x, c2y = x0 + 0.26 * span_in, y0 - 38.0   # Đỉnh cuộn bọt thứ nhất
        c3x, c3y = x0 + 0.52 * span_in, peak_y + 14.0
        c4x, c4y = x0 + 0.82 * span_in, peak_y - 4.0

        # Điểm đỉnh tia phóng qua tường cuối
        crest_jet_x = x_sill_outer + 28.0
        crest_jet_y = peak_y + 2.0
        tip_x = min(x_right_edge - 125.0, max(x_sill_outer + 92.0, x_jump_end))
        tip_y = y_hh + 12.0

        # Đường bao ngoài hữu cơ với các thùy sóng uốn lượn
        jump_body_path = (
            f"M {x0 - 12:.1f},{bed_y:.1f} "
            f"C {x0 + 4:.1f},{bed_y - 4:.1f} {x0 + 6:.1f},{y0:.1f} {c1x:.1f},{c1y:.1f} "
            f"C {c1x - 6:.1f},{c1y - 10:.1f} {c1x + 8:.1f},{c1y - 16:.1f} {c2x:.1f},{c2y:.1f} "
            f"C {c2x + 6:.1f},{c2y - 14:.1f} {c3x - 22:.1f},{c3y + 4:.1f} {c3x:.1f},{c3y - 6:.1f} "
            f"C {c3x + 24:.1f},{c3y - 18:.1f} {c4x - 18:.1f},{c4y - 6:.1f} {c4x:.1f},{c4y:.1f} "
            f"C {x_basin_end + 10:.1f},{c4y - 4:.1f} {crest_jet_x + 26:.1f},{crest_jet_y + 8:.1f} {tip_x:.1f},{tip_y - 16:.1f} "
            f"C {tip_x + 12:.1f},{tip_y - 6:.1f} {tip_x + 4:.1f},{tip_y + 8:.1f} {tip_x - 16:.1f},{tip_y + 4:.1f} "
            f"C {tip_x - 24:.1f},{tip_y + 18:.1f} {tip_x - 42:.1f},{tip_y + 22:.1f} {tip_x - 48:.1f},{tip_y + 8:.1f} "
            f"C {x_sill_outer + 34:.1f},{y_hh - 2:.1f} {x_sill_outer + 18:.1f},{sill_top_y - 16:.1f} {x_sill_outer:.1f},{sill_top_y - 6:.1f} "
            f"L {x_sill_outer:.1f},{bed_y:.1f} Z"
        )

        # Lớp cuộn xoáy trung tâm (Mid-tone turbulent body)
        swirl_mid_path = (
            f"M {x0 + 14:.1f},{bed_y - 2:.1f} "
            f"C {c1x + 10:.1f},{c1y + 6:.1f} {c2x + 8:.1f},{c2y + 10:.1f} {c3x + 4:.1f},{c3y + 10:.1f} "
            f"C {c4x - 6:.1f},{c4y + 14:.1f} {x_basin_end - 8:.1f},{sill_top_y - 24:.1f} {x_basin_end:.1f},{sill_top_y - 8:.1f} "
            f"L {x_basin_end:.1f},{bed_y:.1f} Z"
        )

        # Các dải bọt sáng & đường xoáy móc câu (Foam crescents & curling lines)
        foam_details_svg = f"""
        <!-- Lớp phủ bọt sáng phía trên -->
        <path d="M {c2x + 4:.1f},{c2y + 4:.1f}
                 C {c3x:.1f},{c3y - 2:.1f} {c4x:.1f},{c4y + 2:.1f} {crest_jet_x + 16:.1f},{crest_jet_y + 10:.1f}
                 C {tip_x - 10:.1f},{tip_y - 10:.1f} {x_sill_outer + 26:.1f},{sill_top_y - 24:.1f} {x_basin_end - 6:.1f},{sill_top_y - 28:.1f}
                 C {c4x - 12:.1f},{c4y + 24:.1f} {c3x - 10:.1f},{c3y + 22:.1f} {c2x + 4:.1f},{c2y + 4:.1f} Z"
              fill="{c_foam}" opacity="0.52"/>
        <!-- Móc xoáy đầu sóng (Breaking wave curl) -->
        <path d="M {c1x + 4:.1f},{c1y - 2:.1f} C {c1x + 18:.1f},{c1y - 12:.1f} {c2x + 12:.1f},{c2y + 6:.1f} {c1x + 16:.1f},{c1y + 14:.1f}"
              fill="none" stroke="{c_stroke}" stroke-width="2.0" stroke-linecap="round"/>
        <path d="M {c2x + 14:.1f},{c2y + 16:.1f} C {c2x + 34:.1f},{c2y + 6:.1f} {c3x + 12:.1f},{c3y + 26:.1f} {c2x + 24:.1f},{c2y + 38:.1f}"
              fill="none" stroke="{c_foam}" stroke-width="2.6" stroke-linecap="round" opacity="0.85"/>
        <path d="M {c3x + 18:.1f},{c3y + 18:.1f} C {c4x - 8:.1f},{c4y + 10:.1f} {x_basin_end - 18:.1f},{sill_top_y - 34:.1f} {c3x + 32:.1f},{c3y + 42:.1f}"
              fill="none" stroke="{c_foam}" stroke-width="2.4" stroke-linecap="round" opacity="0.8"/>
        <!-- Các giọt nước bắn tung tóe (Splash droplets) -->
        <g class="droplet-anim">
          <ellipse cx="{c1x - 12:.1f}" cy="{c1y - 14:.1f}" rx="4.5" ry="2.5" transform="rotate(-35 {c1x - 12:.1f} {c1y - 14:.1f})" fill="{c_light}" stroke="{c_stroke}" stroke-width="1.3"/>
          <ellipse cx="{c2x + 14:.1f}" cy="{c2y - 16:.1f}" rx="6.0" ry="2.8" transform="rotate(-18 {c2x + 14:.1f} {c2y - 16:.1f})" fill="{c_light}" stroke="{c_stroke}" stroke-width="1.3"/>
          <ellipse cx="{crest_jet_x + 38:.1f}" cy="{crest_jet_y - 4:.1f}" rx="5.5" ry="2.6" transform="rotate(22 {crest_jet_x + 38:.1f} {crest_jet_y - 4:.1f})" fill="{c_light}" stroke="{c_stroke}" stroke-width="1.3"/>
          <ellipse cx="{tip_x + 14:.1f}" cy="{tip_y - 22:.1f}" rx="4.2" ry="2.2" transform="rotate(35 {tip_x + 14:.1f} {tip_y - 22:.1f})" fill="{c_light}" stroke="{c_stroke}" stroke-width="1.3"/>
          <path d="M {tip_x - 36:.1f},{tip_y + 20:.1f} Q {tip_x - 28:.1f},{tip_y + 34:.1f} {tip_x - 18:.1f},{tip_y + 26:.1f} Q {tip_x - 24:.1f},{tip_y + 16:.1f} {tip_x - 36:.1f},{tip_y + 20:.1f} Z"
                fill="{c_light}" stroke="{c_stroke}" stroke-width="1.3"/>
        </g>
        """

        # Các mũi tên tuần hoàn dòng chảy bên trong khối nước nhảy
        internal_arrows_svg = f"""
        <!-- Mũi tên cuốn lên từ chân nước nhảy -->
        <path d="M {x0 + 8:.1f},{bed_y - 11:.1f} Q {c2x - 4:.1f},{bed_y - 12:.1f} {c2x + 16:.1f},{bed_y - 38:.1f}"
              fill="none" stroke="{c_arrow}" stroke-width="2.6" stroke-linecap="round" marker-end="url(#arrowJump)"/>
        <!-- Mũi tên xoáy dâng trước tường cuối bể -->
        <path d="M {x_basin_end - 38:.1f},{bed_y - 22:.1f} Q {x_basin_end - 22:.1f},{bed_y - 42:.1f} {x_basin_end - 16:.1f},{sill_top_y - 18:.1f}"
              fill="none" stroke="{c_arrow}" stroke-width="2.1" stroke-linecap="round" marker-end="url(#arrowJump)"/>
        <!-- Mũi tên tia phóng qua đỉnh tường cuối bể -->
        <path d="M {x_basin_end - 8:.1f},{sill_top_y - 26:.1f} Q {crest_jet_x + 12:.1f},{crest_jet_y + 6:.1f} {tip_x - 18:.1f},{tip_y - 10:.1f}"
              fill="none" stroke="{c_arrow}" stroke-width="2.8" stroke-linecap="round" marker-end="url(#arrowJump)"/>
        """
        pointer_x, pointer_y = crest_jet_x + 10.0, crest_jet_y + 4.0

    else:
        # CHẾ ĐỘ NƯỚC NHẢY NGẬP / SÁT CUỐI BỂ (SUBMERGED / TRANSITIONAL JUMP)
        x0 = x_jump_start
        x_end = min(x_basin_end - 4.0, x_jump_end)
        span = max(85.0, x_end - x0)
        y0 = y_hc
        y_target = y_hh
        peak_y = min(y_target - 8.0, y0 - 0.65 * (y0 - y_target))

        c1x, c1y = x0 + 0.18 * span, y0 - 0.42 * (y0 - y_target) - 12.0
        c2x, c2y = x0 + 0.36 * span, y0 - 0.78 * (y0 - y_target) - 16.0
        c3x, c3y = x0 + 0.62 * span, y_target - 12.0
        c4x, c4y = x0 + 0.84 * span, y_target - 5.0

        jump_body_path = (
            f"M {x0 - 12:.1f},{bed_y:.1f} "
            f"C {x0 + 6:.1f},{bed_y - 4:.1f} {x0 + 8:.1f},{y0:.1f} {c1x:.1f},{c1y:.1f} "
            f"C {c1x + 6:.1f},{c1y - 12:.1f} {c2x - 10:.1f},{c2y + 4:.1f} {c2x:.1f},{c2y:.1f} "
            f"C {c2x + 16:.1f},{c2y - 10:.1f} {c3x - 16:.1f},{c3y - 6:.1f} {c3x:.1f},{c3y:.1f} "
            f"C {c3x + 18:.1f},{c3y + 4:.1f} {c4x:.1f},{c4y:.1f} {x_end:.1f},{y_target:.1f} "
            f"L {x_end:.1f},{bed_y:.1f} Z"
        )

        swirl_mid_path = (
            f"M {x0 + 16:.1f},{bed_y - 2:.1f} "
            f"C {c1x + 10:.1f},{c1y + 8:.1f} {c2x + 8:.1f},{c2y + 12:.1f} {c3x:.1f},{c3y + 12:.1f} "
            f"L {x_end - 10:.1f},{y_target + 14:.1f} L {x_end - 10:.1f},{bed_y:.1f} Z"
        )

        foam_details_svg = f"""
        <path d="M {c1x + 8:.1f},{c1y + 2:.1f}
                 C {c2x:.1f},{c2y - 2:.1f} {c3x:.1f},{c3y + 2:.1f} {x_end - 8:.1f},{y_target + 4:.1f}
                 C {c3x - 6:.1f},{c3y + 22:.1f} {c2x - 4:.1f},{c2y + 22:.1f} {c1x + 8:.1f},{c1y + 2:.1f} Z"
              fill="{c_foam}" opacity="0.55"/>
        <path d="M {c1x + 6:.1f},{c1y - 2:.1f} C {c1x + 20:.1f},{c1y - 10:.1f} {c2x + 10:.1f},{c2y + 8:.1f} {c1x + 18:.1f},{c1y + 14:.1f}"
              fill="none" stroke="{c_stroke}" stroke-width="1.9" stroke-linecap="round"/>
        <path d="M {c2x + 12:.1f},{c2y + 14:.1f} C {c2x + 32:.1f},{c2y + 6:.1f} {c3x + 8:.1f},{c3y + 22:.1f} {c2x + 22:.1f},{c2y + 32:.1f}"
              fill="none" stroke="{c_foam}" stroke-width="2.4" stroke-linecap="round" opacity="0.85"/>
        <g class="droplet-anim">
          <ellipse cx="{c1x - 8:.1f}" cy="{c1y - 12:.1f}" rx="4.2" ry="2.2" transform="rotate(-30 {c1x - 8:.1f} {c1y - 12:.1f})" fill="{c_light}" stroke="{c_stroke}" stroke-width="1.2"/>
          <ellipse cx="{c2x + 12:.1f}" cy="{c2y - 13:.1f}" rx="5.0" ry="2.4" transform="rotate(-15 {c2x + 12:.1f} {c2y - 13:.1f})" fill="{c_light}" stroke="{c_stroke}" stroke-width="1.2"/>
        </g>
        """

        eddy_cx, eddy_cy = c2x + 10.0, 0.5 * (c2y + bed_y)
        internal_arrows_svg = f"""
        <path d="M {x0 + 10:.1f},{bed_y - 10:.1f} Q {c2x:.1f},{bed_y - 12:.1f} {c3x + 12:.1f},{bed_y - 14:.1f}"
              fill="none" stroke="{c_arrow}" stroke-width="2.5" stroke-linecap="round" marker-end="url(#arrowJump)"/>
        <path d="M {eddy_cx + 22:.1f},{eddy_cy - 6:.1f} A 22,12 0 1,0 {eddy_cx - 16:.1f},{eddy_cy + 6:.1f}"
              fill="none" stroke="{c_arrow}" stroke-width="2.1" stroke-linecap="round" marker-end="url(#arrowJump)"/>
        """
        pointer_x, pointer_y = c2x + 16.0, c2y + 2.0

    # Lớp mố nhám tiêu năng USBR nếu được kích hoạt
    baffle_svg = ""
    if is_baffled:
        bx1 = x_toe + 0.44 * (x_basin_end - x_toe)
        bx2 = x_toe + 0.66 * (x_basin_end - x_toe)
        bh = max(15.0, 0.68 * px_per_m_y)
        baffle_svg = f"""
        <rect x="{bx1:.1f}" y="{bed_y - bh:.1f}" width="11" height="{bh:.1f}" fill="#94A3B8" stroke="#334155" stroke-width="1.6"/>
        <rect x="{bx2:.1f}" y="{bed_y - bh*0.85:.1f}" width="11" height="{bh*0.85:.1f}" fill="#94A3B8" stroke="#334155" stroke-width="1.6"/>
        <text x="{(bx1+bx2)/2:.1f}" y="{bed_y - bh - 6:.1f}" font-size="11" font-weight="700" fill="#1E293B" text-anchor="middle">Mố nhám USBR</text>
        """

    # Lớp khoang hàm ếch rỗng cát dưới đáy bể
    cavity_svg = ""
    if cutoff_breached and l_hang > 0.05:
        hang_px = min(135.0, max(38.0, l_hang * px_per_m_x))
        x_cav_left = x_basin_end - hang_px
        y_slab_bot = bed_y + t_end_px
        y_cut_bot = bed_y + hck_px
        cavity_svg = f"""
        <path d="M {x_cav_left:.1f},{y_slab_bot:.1f}
                 Q {x_basin_end - hang_px*0.45:.1f},{y_slab_bot + 16:.1f} {x_basin_end:.1f},{y_cut_bot - 6:.1f}
                 L {x_basin_end:.1f},{y_cut_bot:.1f}
                 L {x_sill_outer:.1f},{y_cut_bot:.1f}
                 Q {x_sill_outer + 26:.1f},{y_cut_bot - 10:.1f} {x_sill_outer + 28:.1f},{bed_y + 18:.1f}
                 L {x_sill_outer + 12:.1f},{bed_y + 12:.1f}
                 L {x_sill_outer:.1f},{y_cut_bot - 12:.1f}
                 L {x_basin_end:.1f},{y_slab_bot:.1f} Z"
              fill="#DFC496" stroke="#B91C1C" stroke-width="1.8" stroke-dasharray="4,3"/>
        <line x1="{x_cav_left + 16:.1f}" y1="{y_slab_bot + 10:.1f}" x2="{x_cav_left - 18:.1f}" y2="{y_slab_bot + 34:.1f}" stroke="#475569" stroke-width="1.5"/>
        <circle cx="{x_cav_left + 16:.1f}" cy="{y_slab_bot + 10:.1f}" r="3.2" fill="#1E293B"/>
        <text x="{x_cav_left - 22:.1f}" y="{y_slab_bot + 38:.1f}" font-size="12.5" font-weight="700" fill="#0F172A" text-anchor="end">Hàm ếch rỗng cát</text>
        <text x="{x_cav_left - 22:.1f}" y="{y_slab_bot + 53:.1f}" font-size="11.5" fill="#334155" text-anchor="end">dưới đáy bể (l = {l_hang:.2f} m)</text>
        """

    # Các mũi tên dòng chảy thượng lưu & mặt tràn WES
    crest_arrows_svg = f"""
    <line x1="42" y1="{0.5*(y_T0 + bed_y):.1f}" x2="106" y2="{0.5*(y_T0 + bed_y):.1f}"
          stroke="#2B6CB0" stroke-width="3.2" marker-end="url(#arrowBlue)"/>
    <path d="M {x_crest - 8:.1f},{y_T0 + 16:.1f} Q {x_crest + 18:.1f},{y_T0 + 20:.1f} {x_crest + 32:.1f},{y_crest + 12:.1f}"
          fill="none" stroke="#3182CE" stroke-width="2.0" marker-end="url(#arrowBlue)" opacity="0.8"/>
    <path d="M {x_crest + 24:.1f},{y_crest + 18:.1f} Q {x_toe - 24:.1f},{bed_y - 24:.1f} {x_toe - 8:.1f},{bed_y - 12:.1f}"
          fill="none" stroke="#2B6CB0" stroke-width="2.2" marker-end="url(#arrowBlue)"/>
    <line x1="{x_toe + 18:.1f}" y1="{bed_y - 11:.1f}" x2="{min(x_jump_start - 12.0, x_toe + 95.0):.1f}" y2="{bed_y - 11:.1f}"
          stroke="#2B6CB0" stroke-width="2.6" marker-end="url(#arrowBlue)"/>
    """ if x_jump_start > x_toe + 38 else ""

    # Hiệu ứng chuyển động CSS (khi bật nút Hiệu ứng dòng chảy động)
    anim_css = """
        @keyframes rollerBreath {
            0%, 100% { transform: scaleY(1.00) translateX(0px); }
            50% { transform: scaleY(1.022) translateX(3px); }
        }
        @keyframes dropletFloat {
            0%, 100% { transform: translate(0px, 0px); opacity: 0.92; }
            50% { transform: translate(4px, -3.5px); opacity: 0.65; }
        }
        @keyframes tailRipple {
            0%, 100% { transform: translateX(0px); }
            50% { transform: translateX(5px); }
        }
        .roller-anim {
            transform-origin: center bottom;
            animation: rollerBreath 2.1s ease-in-out infinite;
        }
        .droplet-anim {
            animation: dropletFloat 1.8s ease-in-out infinite;
        }
        .tail-anim {
            animation: tailRipple 2.8s ease-in-out infinite;
        }
    """ if animate else ""

    mid_basin_x = 0.5 * (x_toe + x_basin_end)
    scour_mid_x = x_sill_outer + 52.0
    label_jump_x = min(x_right_edge - 230.0, max(x_basin_end + 35.0, pointer_x + 36.0))
    label_jump_y = max(28.0, min(pointer_y - 28.0, y_hh0 - 44.0))

    svg = f"""
    <div style="width:100%; background:#FFFFFF; border:1px solid #CBD5E1; border-radius:10px; padding:8px; box-sizing:border-box; box-shadow:0 2px 8px rgba(15,23,42,0.06); display:flex; justify-content:center; align-items:center; overflow:hidden;">
    <svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" xmlns="http://www.w3.org/2000/svg" style="width:100%; height:auto; max-height:62vh; font-family: 'Segoe UI', Arial, sans-serif; display:block;">
      <defs>
        <style>{anim_css}</style>
        <!-- Chuyển sắc nước thượng lưu & hạ lưu -->
        <linearGradient id="waterBlueGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#CBE7F8" stop-opacity="0.92"/>
          <stop offset="100%" stop-color="#7CC4FA" stop-opacity="0.72"/>
        </linearGradient>
        <!-- Chuyển sắc hòa trộn mượt từ tia xanh sang thân nước nhảy -->
        <linearGradient id="jumpGrad" x1="0" y1="0.2" x2="1" y2="0.1">
          <stop offset="0%" stop-color="#7CC4FA" stop-opacity="0.85"/>
          <stop offset="12%" stop-color="{c_deep}" stop-opacity="0.92"/>
          <stop offset="55%" stop-color="{c_mid}" stop-opacity="0.88"/>
          <stop offset="100%" stop-color="{c_light}" stop-opacity="0.86"/>
        </linearGradient>
        <linearGradient id="scourGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#D98A8A" stop-opacity="0.55"/>
          <stop offset="100%" stop-color="#B91C1C" stop-opacity="0.32"/>
        </linearGradient>
        <!-- Vân gạch chéo nền đất cát -->
        <pattern id="soilHatch" width="10" height="10" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
          <line x1="0" y1="0" x2="0" y2="10" stroke="{hatch_stroke}" stroke-width="1.2" />
        </pattern>
        <!-- Vân hạt cốt liệu bê tông -->
        <pattern id="concreteSpeckle" width="24" height="24" patternUnits="userSpaceOnUse">
          <rect width="24" height="24" fill="#CBD5E1"/>
          <circle cx="5" cy="6" r="1.1" fill="#94A3B8"/>
          <circle cx="16" cy="4" r="0.9" fill="#64748B" opacity="0.6"/>
          <circle cx="11" cy="15" r="1.3" fill="#94A3B8"/>
          <circle cx="20" cy="19" r="1.0" fill="#64748B" opacity="0.5"/>
          <circle cx="4" cy="20" r="0.8" fill="#94A3B8"/>
        </pattern>
        <marker id="arrowBlue" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#2B6CB0"/>
        </marker>
        <marker id="arrowJump" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="{c_arrow}"/>
        </marker>
        <marker id="arrowScour" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#B91C1C"/>
        </marker>
      </defs>

      <!-- Nền trắng tinh khiết -->
      <rect x="0" y="0" width="{W}" height="{H}" rx="8" fill="#FFFFFF"/>

      <!-- LỚP 1: NỀN ĐỊA CHẤT & HỐ XÓI CỤC BỘ -->
      <rect x="{x_left_edge}" y="{bed_y}" width="{x_right_edge - x_left_edge}" height="{H - bed_y - 8}" fill="{soil_bg}"/>
      <rect x="{x_left_edge}" y="{bed_y}" width="{x_right_edge - x_left_edge}" height="24" fill="url(#soilHatch)" opacity="0.65"/>
      <line x1="{x_left_edge}" y1="{bed_y}" x2="{x_right_edge}" y2="{bed_y}" stroke="#9C8265" stroke-width="1.6"/>

      <!-- Khối nước hạ lưu -->
      <path d="M {x_sill_outer:.1f},{y_hh:.1f}
               Q {(x_sill_outer + x_right_edge)/2:.1f},{y_hh + 5:.1f} {x_right_edge},{y_hh:.1f}
               L {x_right_edge},{bed_y:.1f}
               L {x_sill_outer:.1f},{bed_y:.1f} Z"
            fill="url(#waterBlueGrad)"/>

      <!-- Hố xói cục bộ phía sau chân khay -->
      <path d="M {x_sill_outer:.1f},{bed_y:.1f}
               C {x_sill_outer + 14:.1f},{y_scour_bot:.1f} {scour_mid_x + 28:.1f},{y_scour_bot + 4:.1f} {x_scour_end:.1f},{bed_y:.1f} Z"
            fill="url(#scourGrad)" stroke="#B91C1C" stroke-width="2" stroke-dasharray="5,4"/>

      <!-- Khoang hàm ếch rỗng cát dưới đáy bể -->
      {cavity_svg}

      <!-- LỚP 2: DÒNG CHẢY THƯỢNG LƯU & TIA SIÊU TỚI HẠN -->
      <path d="{super_water_path}" fill="url(#waterBlueGrad)"/>
      <path d="{super_top_line}" fill="none" stroke="#3182CE" stroke-width="2.2" stroke-linecap="round"/>
      {crest_arrows_svg}

      <!-- LỚP 3: HIỆU ỨNG ĐỒ HỌA NƯỚC NHẢY HỮU CƠ ĐA TẦNG -->
      <g class="roller-anim">
        <path d="{jump_body_path}" fill="url(#jumpGrad)" stroke="{c_stroke}" stroke-width="1.9" stroke-linejoin="round"/>
        <path d="{swirl_mid_path}" fill="{c_deep}" opacity="0.32"/>
        {foam_details_svg}
        {internal_arrows_svg}
      </g>

      <!-- LỚP 4: KẾT CẤU BÊ TÔNG ĐẬP TRÀN, BẢN ĐÁY & CHÂN KHAY -->
      <rect x="{x_weir_up - 16:.1f}" y="{bed_y:.1f}" width="{x_toe - x_weir_up + 16:.1f}" height="{t_main_px + 5:.1f}"
            fill="url(#concreteSpeckle)" stroke="#475569" stroke-width="1.6"/>
      <path d="M {x_weir_up:.1f},{bed_y:.1f}
               L {x_weir_up:.1f},{y_crest:.1f}
               Q {x_weir_up + 18:.1f},{y_crest - 8:.1f} {x_crest:.1f},{y_crest:.1f}
               C {x_crest + 22:.1f},{y_crest + 12:.1f} {x_toe - 42:.1f},{bed_y:.1f} {x_toe:.1f},{bed_y:.1f} Z"
            fill="url(#concreteSpeckle)" stroke="#475569" stroke-width="1.8"/>
      <path d="M {x_toe:.1f},{bed_y:.1f}
               L {x_basin_end:.1f},{bed_y:.1f}
               L {x_basin_end:.1f},{sill_top_y:.1f}
               L {x_sill_outer:.1f},{sill_top_y:.1f}
               L {x_sill_outer:.1f},{bed_y + hck_px:.1f}
               L {x_basin_end:.1f},{bed_y + hck_px:.1f}
               L {x_basin_end:.1f},{bed_y + t_end_px:.1f}
               L {x_toe:.1f},{bed_y + t_main_px:.1f} Z"
            fill="url(#concreteSpeckle)" stroke="#475569" stroke-width="1.8"/>
      {baffle_svg}

      <!-- LỚP 5: ĐƯỜNG MỰC NƯỚC & NHÃN CHÚ THÍCH KỸ THUẬT -->
      <line x1="{x_toe - 15:.1f}" y1="{y_hh0:.1f}" x2="{x_right_edge - 15:.1f}" y2="{y_hh0:.1f}"
            stroke="#2B6CB0" stroke-width="2" stroke-dasharray="7,5"/>
      <text x="{x_right_edge - 16:.1f}" y="{y_hh0 - 17:.1f}" font-size="13" font-weight="700" fill="#0F172A" text-anchor="end">MNHL Thiết kế</text>
      <text x="{x_right_edge - 16:.1f}" y="{y_hh0 - 3:.1f}" font-size="11.5" fill="#334155" text-anchor="end">(Design TWL, hh0 = {hh0:.2f} m)</text>

      <path d="M {x_sill_outer:.1f},{y_hh:.1f} Q {(x_sill_outer + x_right_edge)/2:.1f},{y_hh + 5:.1f} {x_right_edge - 15:.1f},{y_hh:.1f}"
            fill="none" stroke="#3182CE" stroke-width="2.2" class="tail-anim"/>
      <text x="{x_right_edge - 16:.1f}" y="{y_hh - 17:.1f}" font-size="13" font-weight="700" fill="#0F172A" text-anchor="end">MNHL Hiện trạng</text>
      <text x="{x_right_edge - 16:.1f}" y="{y_hh - 3:.1f}" font-size="11.5" fill="#1E40AF" text-anchor="end">(ΔHh = {params['dHh']:.2f} m, hh = {hh:.2f} m)</text>

      <!-- Nhãn chiều dài bể Lb -->
      <text x="{mid_basin_x:.1f}" y="{bed_y + 13:.1f}" font-size="12" font-weight="700" fill="#0F172A" text-anchor="middle">Lb = {Lb:.1f} m</text>

      <!-- Chú thích chế độ nước nhảy -->
      <line x1="{pointer_x:.1f}" y1="{pointer_y:.1f}" x2="{label_jump_x - 8:.1f}" y2="{label_jump_y + 4:.1f}" stroke="#475569" stroke-width="1.5"/>
      <circle cx="{pointer_x:.1f}" cy="{pointer_y:.1f}" r="3.4" fill="#1E293B"/>
      <text x="{label_jump_x:.1f}" y="{label_jump_y:.1f}" font-size="13.5" font-weight="700" fill="#0F172A">{jump_label}</text>
      <text x="{label_jump_x:.1f}" y="{label_jump_y + 16:.1f}" font-size="11.5" fill="#475569">{jump_sub}</text>

      <!-- Đo chiều sâu hố xói Δzs -->
      <line x1="{scour_mid_x:.1f}" y1="{bed_y + 3:.1f}" x2="{scour_mid_x:.1f}" y2="{y_scour_bot - 3:.1f}"
            stroke="#B91C1C" stroke-width="1.6" marker-start="url(#arrowScour)" marker-end="url(#arrowScour)"/>
      <circle cx="{scour_mid_x + 16:.1f}" cy="{bed_y + scour_depth_px*0.48:.1f}" r="3.2" fill="#1E293B"/>
      <line x1="{scour_mid_x + 16:.1f}" y1="{bed_y + scour_depth_px*0.48:.1f}" x2="{scour_mid_x + 44:.1f}" y2="{bed_y + scour_depth_px*0.48:.1f}" stroke="#475569" stroke-width="1.4"/>
      <text x="{scour_mid_x + 48:.1f}" y="{bed_y + scour_depth_px*0.42:.1f}" font-size="12.5" font-weight="700" fill="#0F172A">Hố xói cơ học</text>
      <text x="{scour_mid_x + 48:.1f}" y="{bed_y + scour_depth_px*0.42 + 16:.1f}" font-size="12.5" font-weight="700" fill="#0F172A">Δzs = {dzs:.2f} m</text>
      <text x="{scour_mid_x + 48:.1f}" y="{bed_y + scour_depth_px*0.42 + 31:.1f}" font-size="11" fill="#334155">{'(Xói hẫng chân khay)' if cutoff_breached else '(An toàn chân khay)'}</text>
    </svg>
    </div>
    """
    return svg
