import re
import numpy as np


def render_weir_svg(params: dict, res: dict, animate: bool = True) -> str:
    """
    Sinh đồ họa vector SVG động mô phỏng mặt cắt dọc đập tràn WES, bể tiêu năng hữu hạn,
    biên dạng nước nhảy chuẩn thủy lực (tanh/roller profile + bọt khí + xoáy cuộn),
    hố xói cục bộ và khoang hàm ếch nền móng.
    """
    W, H = 1040, 455
    bed_y = 296.0  # Cao độ đáy bể tiêu năng trên khung ảnh SVG (px)

    Lb = float(params["Lb"])
    T0 = float(params["T0"])
    hh0 = float(res["hh0"])
    hh = float(res["hh"])
    hc = float(res["hc"])
    h2 = float(res["h2"])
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

    # Hệ số tỷ lệ quy đổi mét -> pixel
    px_per_m_x = min(19.5, max(11.5, 370.0 / max(12.0, Lb)))
    max_h_up = max(T0, hh0 + 1.0, 5.5)
    px_per_m_y = min(28.0, max(16.0, 175.0 / max(4.5, max_h_up)))

    x_left_edge = 20.0
    x_weir_up = 135.0
    x_crest = 172.0
    x_toe = 265.0  # Mặt cắt co hẹp c-c (x = 0 m)
    x_basin_end = x_toe + Lb * px_per_m_x
    x_sill_outer = x_basin_end + 14.0
    x_right_edge = 1020.0

    crest_h_m = max(3.2, T0 * 0.72)
    y_crest = bed_y - crest_h_m * px_per_m_y
    y_T0 = bed_y - T0 * px_per_m_y
    y_hh0 = bed_y - hh0 * px_per_m_y
    y_hh = bed_y - hh * px_per_m_y
    y_hc = bed_y - max(0.24, hc) * px_per_m_y

    # Chiều dày kết cấu (px)
    t_main_px = max(12.0, min(26.0, dbt_main * px_per_m_y * 0.85))
    t_end_px = max(9.0, min(26.0, dbt_end * px_per_m_y * 0.85))
    hck_px = max(26.0, min(64.0, hck * px_per_m_y * 0.95))
    sill_h_px = max(12.0, min(22.0, 0.65 * px_per_m_y))

    # Tọa độ nước nhảy
    x_jump_start = min(x_basin_end + 25.0, x_toe + xj * px_per_m_x)
    x_jump_end = min(x_right_edge - 95.0, x_toe + Lj * px_per_m_x)
    if x_jump_end - x_jump_start < 95.0:
        x_jump_end = x_jump_start + 95.0

    # Hố xói cục bộ (kẹp trần hiển thị để chữ không bao giờ bị cắt khỏi đáy SVG)
    scour_depth_px = min(98.0, max(12.0, dzs * min(px_per_m_y * 0.85, 14.0)))
    x_scour_end = min(x_right_edge - 75.0, x_sill_outer + 155.0)
    y_scour_bot = bed_y + scour_depth_px

    # Màu sắc theo phân vùng chế độ tiêu năng
    if Lj_Lb <= 0.85 and res["sigma_j"] >= 1.05:
        c_core_1, c_core_2, c_stroke = "#6EE7B7", "#10B981", "#047857"
        jump_label = "Nước nhảy ngập ổn định trong bể"
        jump_sub = "(Submerged Hydraulic Jump)"
    elif Lj_Lb <= 1.05:
        c_core_1, c_core_2, c_stroke = "#FDE68A", "#F59E0B", "#B45309"
        jump_label = "Nước nhảy dịch sát / tràn ngưỡng cuối"
        jump_sub = "(Transitional / Secondary Jump)"
    else:
        c_core_1, c_core_2, c_stroke = "#FDA4AF", "#E11D48", "#9F1239"
        jump_label = "Nước nhảy bị đẩy ra ngoài bể"
        jump_sub = "(Jump Sweep-out)"

    soil_bg = "#CBD5E1" if is_rock else "#E5D3B3"
    hatch_stroke = "#64748B" if is_rock else "#B89F78"

    # 1. KHỐI NƯỚC LIỀN MẠCH TỪ THƯỢNG LƯU ĐẾN CHÂN NƯỚC NHẢY (KHÔNG CẮT GÃY)
    if x_jump_start > x_toe + 6:
        mid_super_x = 0.5 * (x_toe + x_jump_start)
        super_water_path = (
            f"M {x_left_edge},{y_T0:.1f} "
            f"L {x_crest - 15},{y_T0:.1f} "
            f"C {x_crest + 25},{y_T0:.1f} {x_toe - 30},{y_hc - 6:.1f} {x_toe},{y_hc:.1f} "
            f"Q {mid_super_x:.1f},{y_hc - 3:.1f} {x_jump_start + 4:.1f},{y_hc:.1f} "
            f"L {x_jump_start + 4:.1f},{bed_y:.1f} "
            f"L {x_toe:.1f},{bed_y:.1f} "
            f"C {x_toe - 38},{bed_y:.1f} {x_crest + 18},{y_crest:.1f} {x_crest},{y_crest:.1f} "
            f"L {x_weir_up},{y_crest:.1f} L {x_weir_up},{bed_y:.1f} L {x_left_edge},{bed_y:.1f} Z"
        )
    else:
        super_water_path = (
            f"M {x_left_edge},{y_T0:.1f} "
            f"L {x_crest - 15},{y_T0:.1f} "
            f"C {x_crest + 25},{y_T0:.1f} {x_toe - 25},{y_hc - 4:.1f} {x_toe},{y_hc:.1f} "
            f"L {x_toe + 4:.1f},{bed_y:.1f} "
            f"C {x_toe - 38},{bed_y:.1f} {x_crest + 18},{y_crest:.1f} {x_crest},{y_crest:.1f} "
            f"L {x_weir_up},{y_crest:.1f} L {x_weir_up},{bed_y:.1f} L {x_left_edge},{bed_y:.1f} Z"
        )

    # 2. BIÊN DẠNG MẶT NƯỚC NHẢY CHUẨN THỦY LỰC (HAGER / RAJARATNAM TANH PROFILE)
    # Mặt nước dâng liên tục từ y_hc lên y_target kèm gợn sóng sủi bọt tự nhiên
    n_pts = 48
    xs = np.linspace(x_jump_start, x_jump_end, n_pts)
    xi = (xs - x_jump_start) / max(1.0, x_jump_end - x_jump_start)  # 0 -> 1

    # Đường cong tăng đơn điệu S-curve (tanh) đặc trưng của nước nhảy
    profile_base = np.tanh(2.6 * xi) / np.tanh(2.6)

    if Lj_Lb <= 1.02:
        # Nước nhảy nằm trong bể: mặt nước dâng mượt từ y_hc lên y_hh
        y_top = y_hc + (y_hh - y_hc) * profile_base
        # Thêm gợn sóng sủi bọt tự nhiên giảm dần về cuối nước nhảy
        ripple = -5.5 * np.sin(5.5 * np.pi * xi) * np.exp(-2.2 * xi) * np.sin(np.pi * xi)
        y_top = y_top + ripple
        y_bot = np.full_like(xs, bed_y)
    else:
        # Nước nhảy phóng xa qua tường cuối bể:
        # Mặt nước dâng lên theo biên dạng nước nhảy, vồng nhẹ qua đỉnh tường cuối bể rồi đổ xuống MNHL
        sill_top_y = bed_y - sill_h_px
        y_crest_jet = min(y_hh - 14.0, sill_top_y - max(18.0, hc * px_per_m_y * 1.4))
        y_top = np.zeros_like(xs)
        y_bot = np.full_like(xs, bed_y)

        for idx, x_val in enumerate(xs):
            t = xi[idx]
            if x_val <= x_basin_end:
                # Bên trong bể: dâng theo đường cong nước nhảy hướng tới đỉnh tường cuối
                local_t = (x_val - x_jump_start) / max(1.0, x_basin_end - x_jump_start)
                y_top[idx] = y_hc + (y_crest_jet - y_hc) * (np.tanh(2.2 * local_t) / np.tanh(2.2))
                y_top[idx] -= 4.5 * np.sin(4.0 * np.pi * local_t) * np.sin(np.pi * local_t)
            elif x_val <= x_sill_outer:
                # Đỉnh tia nước vọt qua tường cuối
                y_top[idx] = y_crest_jet - 3.0
                y_bot[idx] = sill_top_y
            else:
                # Phóng qua tường cuối: tia nước cong parabol cắm xuống mực nước hạ lưu y_hh
                out_t = (x_val - x_sill_outer) / max(1.0, x_jump_end - x_sill_outer)
                y_top[idx] = (y_crest_jet - 3.0) + (y_hh - (y_crest_jet - 3.0)) * (out_t ** 1.35)
                y_top[idx] -= 5.0 * np.sin(3.0 * np.pi * out_t) * (1.0 - out_t)
                # Đáy tia nước hạ dần từ đỉnh tường xuống đáy sông hạ lưu
                y_bot[idx] = sill_top_y + (bed_y - sill_top_y) * min(1.0, out_t * 1.45)

    # Xây dựng chuỗi đa giác khép kín của vùng nước nhảy
    top_coords = " ".join([f"{x:.1f},{y:.1f}" for x, y in zip(xs, y_top)])
    bot_coords = " ".join([f"{x:.1f},{y:.1f}" for x, y in zip(xs[::-1], y_bot[::-1])])
    jump_polygon_path = f"M {top_coords} L {bot_coords} Z"

    # Đường viền mặt trên sủi bọt (Surface Roller Crest)
    roller_surface_line = f"M {xs[0]:.1f},{y_top[0]:.1f} " + " ".join([f"L {x:.1f},{y:.1f}" for x, y in zip(xs[1:], y_top[1:])])

    # Lớp cuộn xoáy bề mặt (Surface Roller - 38% chiều sâu phía trên của nước nhảy)
    y_roller_lower = y_top + 0.42 * (y_bot - y_top)
    roller_top_coords = " ".join([f"{x:.1f},{y:.1f}" for x, y in zip(xs[:36], y_top[:36])])
    roller_bot_coords = " ".join([f"{x:.1f},{y:.1f}" for x, y in zip(xs[:36][::-1], y_roller_lower[:36][::-1])])
    surface_roller_path = f"M {roller_top_coords} L {roller_bot_coords} Z"

    # Các túi bọt khí xoáy tròn (Foam Eddies) dọc theo lớp xoáy bề mặt
    foam_bubbles_svg = ""
    for frac, r_bx, r_by in [(0.15, 16, 7), (0.30, 22, 9), (0.48, 25, 10), (0.65, 20, 8), (0.80, 14, 6)]:
        idx_b = min(n_pts - 1, int(frac * (n_pts - 1)))
        bx = xs[idx_b]
        by = y_top[idx_b] + r_by + 2.0
        foam_bubbles_svg += (
            f'<ellipse cx="{bx:.1f}" cy="{by:.1f}" rx="{r_bx}" ry="{r_by}" '
            f'fill="#FFFFFF" opacity="0.34" />'
        )

    # Mũi tên tuần hoàn đặc trưng của nước nhảy:
    # - Mũi tên dưới: tia chính đi dọc đáy từ trái sang phải
    # - Mũi tên trên: dòng hồi lưu ngược chiều trên mặt cuộn xoáy
    mid_idx = int(0.38 * (n_pts - 1))
    xm = xs[mid_idx]
    ym_top = y_top[mid_idx]
    ym_bot = y_bot[mid_idx]
    eddy_cy = 0.5 * (ym_top + ym_bot)
    eddy_rx = min(34.0, 0.22 * (x_jump_end - x_jump_start))
    eddy_ry = max(10.0, 0.24 * (ym_bot - ym_top))

    eddy_arrows_svg = f"""
    <!-- Tia dòng chính ở tầng đáy -->
    <path d="M {x_jump_start + 14:.1f},{bed_y - 10:.1f} Q {xm:.1f},{bed_y - 13:.1f} {xm + eddy_rx + 18:.1f},{bed_y - 18:.1f}"
          fill="none" stroke="{c_stroke}" stroke-width="2.4" marker-end="url(#arrowRed)"/>
    <!-- Vòng xoáy hồi lưu ngược chiều ở tầng mặt (Surface Roller) -->
    <path d="M {xm + eddy_rx:.1f},{eddy_cy - 2:.1f}
             A {eddy_rx:.1f},{eddy_ry:.1f} 0 1,0 {xm - eddy_rx*0.7:.1f},{eddy_cy + eddy_ry*0.6:.1f}"
          fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" marker-end="url(#arrowWhite)" opacity="0.9"/>
    """

    # Lớp mố nhám nếu có
    baffle_svg = ""
    if is_baffled:
        bx1 = x_toe + 0.42 * (x_basin_end - x_toe)
        bx2 = x_toe + 0.65 * (x_basin_end - x_toe)
        bh = max(14.0, 0.65 * px_per_m_y)
        baffle_svg = f"""
        <rect x="{bx1:.1f}" y="{bed_y - bh:.1f}" width="11" height="{bh:.1f}" fill="#64748B" stroke="#1E293B" stroke-width="1.5"/>
        <rect x="{bx2:.1f}" y="{bed_y - bh*0.85:.1f}" width="11" height="{bh*0.85:.1f}" fill="#64748B" stroke="#1E293B" stroke-width="1.5"/>
        <text x="{(bx1+bx2)/2:.1f}" y="{bed_y - bh - 6:.1f}" font-size="11" font-weight="700" fill="#1E293B" text-anchor="middle">Mố nhám USBR</text>
        """

    # Lớp khoang hàm ếch dưới đáy bể nếu xói vượt đáy chân khay
    cavity_svg = ""
    if cutoff_breached and l_hang > 0.05:
        hang_px = min(130.0, max(35.0, l_hang * px_per_m_x))
        x_cav_left = x_basin_end - hang_px
        y_slab_bot = bed_y + t_end_px
        y_cut_bot = bed_y + hck_px
        cavity_svg = f"""
        <path d="M {x_cav_left:.1f},{y_slab_bot:.1f}
                 Q {x_basin_end - hang_px*0.45:.1f},{y_slab_bot + 15:.1f} {x_basin_end:.1f},{y_cut_bot - 6:.1f}
                 L {x_basin_end:.1f},{y_cut_bot:.1f}
                 L {x_sill_outer:.1f},{y_cut_bot:.1f}
                 Q {x_sill_outer + 24:.1f},{y_cut_bot - 10:.1f} {x_sill_outer + 26:.1f},{bed_y + 16:.1f}
                 L {x_sill_outer + 12:.1f},{bed_y + 10:.1f}
                 L {x_sill_outer:.1f},{y_cut_bot - 12:.1f}
                 L {x_basin_end:.1f},{y_slab_bot:.1f} Z"
              fill="#FDE68A" stroke="#B91C1C" stroke-width="1.8" stroke-dasharray="4,3"/>
        <line x1="{x_cav_left + 14:.1f}" y1="{y_slab_bot + 10:.1f}" x2="{x_cav_left - 22:.1f}" y2="{y_slab_bot + 34:.1f}" stroke="#7F1D1D" stroke-width="1.4"/>
        <text x="{x_cav_left - 26:.1f}" y="{y_slab_bot + 38:.1f}" font-size="12" font-weight="700" fill="#7F1D1D" text-anchor="end">Hàm ếch rỗng cát</text>
        <text x="{x_cav_left - 26:.1f}" y="{y_slab_bot + 53:.1f}" font-size="11" fill="#991B1B" text-anchor="end">dưới đáy bể (l = {l_hang:.2f} m)</text>
        """

    # Đường dòng chảy động liên tục (Streamline)
    mid_j_idx = int(0.55 * (n_pts - 1))
    flow_stream = (
        f"M {x_left_edge + 15},{y_T0 + 18:.1f} "
        f"L {x_crest - 12},{y_T0 + 18:.1f} "
        f"C {x_crest + 20},{y_T0 + 18:.1f} {x_toe - 28},{bed_y - 12:.1f} {x_toe + 10},{bed_y - 9:.1f} "
        f"L {x_jump_start + 12},{bed_y - 9:.1f} "
        f"Q {xs[mid_j_idx]:.1f},{0.5*(y_top[mid_j_idx] + y_bot[mid_j_idx]):.1f} {x_jump_end + 12},{y_hh + 14:.1f} "
        f"L {x_right_edge - 20},{y_hh + 14:.1f}"
    )

    anim_css = """
        @keyframes flowDash {
            to { stroke-dashoffset: -48; }
        }
        @keyframes pulseFoam {
            0%, 100% { transform: translateY(0px); }
            50% { transform: translateY(-2px); }
        }
        @keyframes waveTail {
            0%, 100% { transform: translateX(0px); }
            50% { transform: translateX(4px); }
        }
        .stream-anim {
            stroke-dasharray: 14, 10;
            animation: flowDash 1.1s linear infinite;
        }
        .foam-anim {
            animation: pulseFoam 2.0s ease-in-out infinite;
        }
        .tail-anim {
            animation: waveTail 2.6s ease-in-out infinite;
        }
    """ if animate else ""

    mid_basin_x = 0.5 * (x_toe + x_basin_end)
    scour_mid_x = x_sill_outer + 52.0
    peak_top_y = float(np.min(y_top))
    label_jump_x = min(x_right_edge - 210.0, max(x_basin_end + 20.0, xs[mid_j_idx] + 25.0))
    label_jump_y = max(28.0, min(peak_top_y - 24.0, y_hh0 - 42.0))

    svg = f"""
    <div style="width:100%; background:#FFFFFF; border:1px solid #CBD5E1; border-radius:10px; padding:8px; box-sizing:border-box; box-shadow:0 2px 8px rgba(15,23,42,0.06); display:flex; justify-content:center; align-items:center; overflow:hidden;">
    <svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" xmlns="http://www.w3.org/2000/svg" style="width:100%; height:auto; max-height:62vh; font-family: 'Segoe UI', Arial, sans-serif; display:block;">
      <defs>
        <style>{anim_css}</style>
        <linearGradient id="waterGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#BAE6FD" stop-opacity="0.88"/>
          <stop offset="100%" stop-color="#38BDF8" stop-opacity="0.58"/>
        </linearGradient>
        <linearGradient id="jumpBodyGrad" x1="0" y1="0" x2="1" y2="0.2">
          <stop offset="0%" stop-color="{c_core_2}" stop-opacity="0.86"/>
          <stop offset="55%" stop-color="{c_core_1}" stop-opacity="0.78"/>
          <stop offset="100%" stop-color="#7DD3FC" stop-opacity="0.72"/>
        </linearGradient>
        <linearGradient id="scourGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#FCA5A5" stop-opacity="0.55"/>
          <stop offset="100%" stop-color="#DC2626" stop-opacity="0.35"/>
        </linearGradient>
        <pattern id="soilHatch" width="12" height="12" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
          <line x1="0" y1="0" x2="0" y2="12" stroke="{hatch_stroke}" stroke-width="1.3" />
        </pattern>
        <marker id="arrowBlue" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#0369A1"/>
        </marker>
        <marker id="arrowRed" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="{c_stroke}"/>
        </marker>
        <marker id="arrowWhite" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#FFFFFF"/>
        </marker>
      </defs>

      <rect x="0" y="0" width="{W}" height="{H}" rx="8" fill="#F8FAFC"/>

      <!-- LỚP 1: NỀN ĐỊA CHẤT & HỐ XÓI CỤC BỘ -->
      <rect x="{x_left_edge}" y="{bed_y}" width="{x_right_edge - x_left_edge}" height="{H - bed_y - 10}" fill="{soil_bg}"/>
      <rect x="{x_left_edge}" y="{bed_y}" width="{x_right_edge - x_left_edge}" height="{H - bed_y - 10}" fill="url(#soilHatch)" opacity="0.55"/>
      <line x1="{x_left_edge}" y1="{bed_y}" x2="{x_right_edge}" y2="{bed_y}" stroke="#8C7355" stroke-width="1.8"/>

      <!-- Khối nước hạ lưu -->
      <path d="M {x_sill_outer:.1f},{y_hh:.1f}
               Q {(x_sill_outer + x_right_edge)/2:.1f},{y_hh + 5:.1f} {x_right_edge},{y_hh:.1f}
               L {x_right_edge},{bed_y:.1f}
               L {x_sill_outer:.1f},{bed_y:.1f} Z"
            fill="url(#waterGrad)"/>

      <!-- Hố xói cục bộ phía sau chân khay -->
      <path d="M {x_sill_outer:.1f},{bed_y:.1f}
               C {x_sill_outer + 15:.1f},{y_scour_bot:.1f} {scour_mid_x + 30:.1f},{y_scour_bot + 4:.1f} {x_scour_end:.1f},{bed_y:.1f} Z"
            fill="url(#scourGrad)" stroke="#B91C1C" stroke-width="2" stroke-dasharray="5,4"/>

      <!-- Khoang hàm ếch dưới bản đáy -->
      {cavity_svg}

      <!-- LỚP 2: DÒNG CHẢY THƯỢNG LƯU & TIA SIÊU TỚI HẠN -->
      <path d="{super_water_path}" fill="url(#waterGrad)" stroke="#0284C7" stroke-width="1.8"/>

      <!-- LỚP 3: KHỐI NƯỚC NHẢY HÌNH THÁI THỦY LỰC + CUỘN XOÁY BỌT KHÍ -->
      <g class="foam-anim">
        <!-- Thân nước nhảy hòa trộn chuyển tiếp sang dòng hạ lưu -->
        <path d="{jump_polygon_path}" fill="url(#jumpBodyGrad)" />
        <!-- Tầng cuộn xoáy bề mặt (Surface Roller) -->
        <path d="{surface_roller_path}" fill="#FFFFFF" opacity="0.22"/>
        <!-- Các túi bọt khí sủi bọt -->
        {foam_bubbles_svg}
        <!-- Đường biên mặt trên sủi bọt -->
        <path d="{roller_surface_line}" fill="none" stroke="{c_stroke}" stroke-width="2.4" stroke-linecap="round"/>
        <!-- Mũi tên tia đáy & xoáy hồi lưu -->
        {eddy_arrows_svg}
      </g>

      <!-- Đường dòng chảy chuyển động -->
      <path d="{flow_stream}" fill="none" stroke="#0369A1" stroke-width="2.0" class="stream-anim" opacity="0.68"/>

      <!-- LỚP 4: KẾT CẤU BÊ TÔNG ĐẬP TRÀN, BẢN ĐÁY & CHÂN KHAY -->
      <rect x="{x_weir_up - 16:.1f}" y="{bed_y:.1f}" width="{x_toe - x_weir_up + 16:.1f}" height="{t_main_px + 6:.1f}"
            fill="#94A3B8" stroke="#334155" stroke-width="1.8"/>
      <path d="M {x_weir_up:.1f},{bed_y:.1f}
               L {x_weir_up:.1f},{y_crest:.1f}
               Q {x_weir_up + 18:.1f},{y_crest - 8:.1f} {x_crest:.1f},{y_crest:.1f}
               C {x_crest + 22:.1f},{y_crest + 12:.1f} {x_toe - 42:.1f},{bed_y:.1f} {x_toe:.1f},{bed_y:.1f} Z"
            fill="#CBD5E1" stroke="#334155" stroke-width="2"/>
      <path d="M {x_toe:.1f},{bed_y:.1f}
               L {x_basin_end:.1f},{bed_y:.1f}
               L {x_basin_end:.1f},{bed_y - sill_h_px:.1f}
               L {x_sill_outer:.1f},{bed_y - sill_h_px:.1f}
               L {x_sill_outer:.1f},{bed_y + hck_px:.1f}
               L {x_basin_end:.1f},{bed_y + hck_px:.1f}
               L {x_basin_end:.1f},{bed_y + t_end_px:.1f}
               L {x_toe:.1f},{bed_y + t_main_px:.1f} Z"
            fill="#CBD5E1" stroke="#334155" stroke-width="2"/>
      {baffle_svg}

      <!-- LỚP 5: ĐƯỜNG MỰC NƯỚC & NHÃN CHÚ THÍCH KỸ THUẬT -->
      <line x1="{x_toe - 15:.1f}" y1="{y_hh0:.1f}" x2="{x_right_edge - 15:.1f}" y2="{y_hh0:.1f}"
            stroke="#1E3A8A" stroke-width="2" stroke-dasharray="7,5"/>
      <text x="{x_right_edge - 18:.1f}" y="{y_hh0 - 18:.1f}" font-size="13" font-weight="700" fill="#0F172A" text-anchor="end">MNHL Thiết kế</text>
      <text x="{x_right_edge - 18:.1f}" y="{y_hh0 - 4:.1f}" font-size="11.5" fill="#334155" text-anchor="end">(Design TWL, hh0 = {hh0:.2f} m)</text>

      <path d="M {x_sill_outer:.1f},{y_hh:.1f} Q {(x_sill_outer + x_right_edge)/2:.1f},{y_hh + 5:.1f} {x_right_edge - 15:.1f},{y_hh:.1f}"
            fill="none" stroke="#0284C7" stroke-width="2.4" class="tail-anim"/>
      <text x="{x_right_edge - 18:.1f}" y="{y_hh - 17:.1f}" font-size="13" font-weight="700" fill="#0F172A" text-anchor="end">MNHL Hiện trạng</text>
      <text x="{x_right_edge - 18:.1f}" y="{y_hh - 3:.1f}" font-size="11.5" fill="#0369A1" text-anchor="end">(ΔHh = {params['dHh']:.2f} m, hh = {hh:.2f} m)</text>

      <line x1="42" y1="{0.5*(y_T0 + bed_y):.1f}" x2="105" y2="{0.5*(y_T0 + bed_y):.1f}"
            stroke="#0369A1" stroke-width="2.8" marker-end="url(#arrowBlue)"/>

      <text x="{mid_basin_x:.1f}" y="{bed_y + 13:.1f}" font-size="12" font-weight="700" fill="#0F172A" text-anchor="middle">Lb = {Lb:.1f} m</text>

      <!-- Chú thích nước nhảy -->
      <line x1="{xs[mid_j_idx]:.1f}" y1="{y_top[mid_j_idx]:.1f}" x2="{label_jump_x - 8:.1f}" y2="{label_jump_y + 4:.1f}" stroke="#334155" stroke-width="1.4"/>
      <circle cx="{xs[mid_j_idx]:.1f}" cy="{y_top[mid_j_idx]:.1f}" r="3.2" fill="#0F172A"/>
      <text x="{label_jump_x:.1f}" y="{label_jump_y:.1f}" font-size="13" font-weight="700" fill="#0F172A">{jump_label}</text>
      <text x="{label_jump_x:.1f}" y="{label_jump_y + 16:.1f}" font-size="11.5" fill="#475569">{jump_sub} | Lj/Lb = {Lj_Lb:.2f}</text>

      <!-- Đo chiều sâu hố xói Δzs -->
      <line x1="{scour_mid_x:.1f}" y1="{bed_y + 3:.1f}" x2="{scour_mid_x:.1f}" y2="{y_scour_bot - 3:.1f}"
            stroke="#991B1B" stroke-width="1.6" marker-start="url(#arrowRed)" marker-end="url(#arrowRed)"/>
      <text x="{scour_mid_x + 48:.1f}" y="{bed_y + scour_depth_px*0.42:.1f}" font-size="12.5" font-weight="700" fill="#0F172A">Hố xói cơ học</text>
      <text x="{scour_mid_x + 48:.1f}" y="{bed_y + scour_depth_px*0.42 + 16:.1f}" font-size="12" font-weight="700" fill="#B91C1C">Δzs = {dzs:.2f} m</text>
      <text x="{scour_mid_x + 48:.1f}" y="{bed_y + scour_depth_px*0.42 + 31:.1f}" font-size="11" fill="#475569">{'(Xói hẫng chân khay)' if cutoff_breached else '(An toàn chân khay)'}</text>
    </svg>
    </div>
    """
    # Loại bỏ comment HTML và khoảng trắng đầu dòng để Streamlit Markdown không nhận diện nhầm là code block
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.DOTALL)
    svg = "\n".join(line.strip() for line in svg.splitlines() if line.strip())
    return svg
