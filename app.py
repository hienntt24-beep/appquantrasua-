import streamlit as st
from datetime import datetime
import streamlit.components.v1 as components
st.image("anh.png")
# --- CẤU HÌNH TRANG ---
st.set_page_config(
    page_title="POS Trà Sữa - Hệ Thống Tính Tiền",
    page_icon="🧋",
    layout="wide"
)

# --- CSS TÙY CHỈNH GIAO DIỆN ---
st.markdown("""
    <style>
    .bill-box {
        font-family: 'Courier New', Courier, monospace;
        background-color: #f8f9fa;
        color: #000000;
        padding: 20px;
        border: 1px dashed #333;
        border-radius: 5px;
        white-space: pre-wrap;
        font-size: 14px;
        line-height: 1.4;
    }
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

# --- KHỞI TẠO DỮ LIỆU MẶC ĐỊNH (SESSION STATE) ---
# Lưu ý: Bạn có thể thay thế các link ảnh dưới đây bằng link ảnh copy từ Google Hình Ảnh
if "menu" not in st.session_state:
    st.session_state.menu = {
        "Trà Sữa Trân Châu Đường Đen": {
            "price": 35000,
            "image": "https://images.unsplash.com/photo-1558857563-b371033873b8?w=500&q=80"
        },
        "Trà Đào Cam Sả": {
            "price": 32000,
            "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTSTMNVBwx3AgEPcIA3yVIrhoNK2lg5xYNx5URLIMvc3g&s=10"
        },
        "Matcha Latte Kem Cheese": {
            "price": 42000,
            "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTO8dXgZR-_WuQho0GZCpPregn7Lf2XooGYXm5leARb8A&s=10"
        },
        "Trà Sữa Ô Long Nhài": {
            "price": 30000,
            "image": "https://phache.com.vn/upload/images/oolong-sua.jpg"
        },
        "Hồng Trà Macchiato": {
            "price": 36000,
            "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcT7zU-ooGVhUAKsUw3xJPrLsQqMEqy9t57KH-FgB3i9tF9s9zh2yD6JbsE&s=10"
        },
         "Cà Phê Muối": {
            "price": 25000,
            "image": "https://simexcodl.com.vn/wp-content/uploads/2024/01/ca-phe-muoi-4.jpg"
        },
          "Cà Phê Trứng": {
            "price": 25000,
            "image": "https://blog.dktcdn.net/files/cafe-trung-2.jpg"
        }
        }
if "cart" not in st.session_state:
    st.session_state.cart = []

# Bảng giá Size và Topping
SIZE_PRICES = {
    "Size M (Tiêu chuẩn)": 0,
    "Size L (+5.000đ)": 5000,
    "Size XL (+10.000đ)": 10000
}

TOPPING_PRICES = {
    "Trân châu đen": 5000,
    "Trân châu trắng": 7000,
    "Thạch dừa": 5000,
    "Pudding trứng": 8000,
    "Kem Cheese": 10000,
    "Thạch nha đam": 6000
}

# --- HÀM HỖ TRỢ ---
def format_vnd(amount):
    return f"{amount:,.0f}đ".replace(",", ".")

def generate_receipt_text(cart, customer_name, table_num, discount_percent):
    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    lines = []
    lines.append("==========================================")
    lines.append("           TIỆM TRÀ SỮA HINIE            ")
    lines.append("   ĐC: 123 Đường Nguyễn Huệ, Q.1, TP.HCM  ")
    lines.append("          Hotline: 0909.888.999           ")
    lines.append("==========================================")
    lines.append(f"Thời gian : {now}")
    lines.append(f"Khách hàng: {customer_name if customer_name else 'Khách lẻ'}")
    lines.append(f"Bàn / Thẻ : {table_num if table_num else 'Mang về'}")
    lines.append("------------------------------------------")
    
    subtotal = 0
    for idx, item in enumerate(cart, 1):
        lines.append(f"{idx}. {item['drink']} (x{item['qty']})")
        lines.append(f"   - {item['size']} | Đường: {item['sugar']} | Đá: {item['ice']}")
        if item['toppings']:
            lines.append(f"   - Topping: {', '.join(item['toppings'])}")
        if item['note']:
            lines.append(f"   - Ghi chú: {item['note']}")
        lines.append(f"   Thành tiền: {format_vnd(item['total_price']):>26}")
        lines.append("")
        subtotal += item['total_price']
        
    discount_amount = int(subtotal * (discount_percent / 100))
    final_total = subtotal - discount_amount
    
    lines.append("------------------------------------------")
    lines.append(f"Tạm tính  : {format_vnd(subtotal):>28}")
    if discount_percent > 0:
        lines.append(f"Giảm giá ({discount_percent}%): -{format_vnd(discount_amount):>22}")
    lines.append(f"TỔNG CỘNG : {format_vnd(final_total):>28}")
    lines.append("==========================================")
    lines.append("     Cảm ơn quý khách & Hẹn gặp lại!      ")
    lines.append("==========================================")
    return "\n".join(lines), final_total

# --- SIDEBAR: THÊM MÓN MỚI BẰNG LINK GOOGLE HÌNH ẢNH ---
with st.sidebar:
    st.header("⚙️ Quản Lý Menu")
    st.caption("Thêm món mới bằng cách dán đường link hình ảnh (Copy image address từ Google Images).")
    
    with st.form("add_menu_form", clear_on_submit=True):
        new_name = st.text_input("Tên món nước mới")
        new_price = st.number_input("Giá gốc (VNĐ)", min_value=5000, step=1000, value=30000)
        new_img_url = st.text_input(
            "Link hình ảnh (URL)", 
            placeholder="https://..."
        )
        submitted = st.form_submit_button("➕ Thêm vào Menu")
        
        if submitted:
            if new_name and new_img_url:
                st.session_state.menu[new_name] = {
                    "price": new_price,
                    "image": new_img_url
                }
                st.success(f"Đã thêm '{new_name}' vào thực đơn!")
            else:
                st.error("Vui lòng nhập đầy đủ tên món và đường link ảnh.")

    st.divider()
    st.info("💡 **Mẹo lấy link ảnh Google:** Chuột phải vào ảnh trên Google Hình Ảnh -> Chọn **Sao chép địa chỉ hình ảnh** (Copy image address) -> Dán vào ô trên.")

# --- GIAO DIỆN CHÍNH ---
st.title("🧋 HỆ THỐNG TÍNH TIỀN QUÁN TRÀ SỮA")

col_order, col_bill = st.columns([1.3, 1], gap="large")

# === CỘT TRÁI: CHỌN MÓN & TÙY CHỈNH ===
with col_order:
    st.subheader("1. Chọn Đồ Uống & Tùy Chỉnh")
    
    selected_drink = st.selectbox(
        "Chọn loại nước:",
        options=list(st.session_state.menu.keys())
    )
    
    drink_info = st.session_state.menu[selected_drink]
    
    # Hiển thị hình ảnh & giá gốc của món đang chọn
    img_col, info_col = st.columns([1, 1.5])
    with img_col:
        try:
            st.image(drink_info["image"], use_container_width=True, caption=selected_drink)
        except Exception:
            st.warning("Link ảnh không hợp lệ hoặc bị chặn hiển thị.")
            
    with info_col:
        st.markdown(f"### {selected_drink}")
        st.markdown(f"**Giá cơ bản:** `{format_vnd(drink_info['price'])}`")
        
        selected_size = st.radio(
            "Chọn Size:",
            options=list(SIZE_PRICES.keys()),
            horizontal=False
        )
        
        qty = st.number_input("Số lượng ly:", min_value=1, max_value=50, value=1)

    st.markdown("---")
    
    # Chọn % Đường và % Đá
    c_sugar, c_ice = st.columns(2)
    with c_sugar:
        sugar_level = st.select_slider(
            "Mức đường (%):",
            options=["0%", "30%", "50%", "70%", "100%", "120%"],
            value="70%"
        )
    with c_ice:
        ice_level = st.select_slider(
            "Mức đá (%):",
            options=["0% (Không đá)", "30%", "50%", "70%", "100%", "Đá riêng"],
            value="70%"
        )
        
    # Chọn Topping
    selected_toppings = st.multiselect(
        "Chọn Topping thêm:",
        options=list(TOPPING_PRICES.keys()),
        format_func=lambda x: f"{x} (+{format_vnd(TOPPING_PRICES[x])})"
    )
    
    note = st.text_input("Ghi chú cho pha chế (nếu có):", placeholder="Ví dụ: Ít ngọt, lấy ống hút lớn...")
    
    # Tính nhẩm giá 1 ly hiện tại
    topping_cost = sum(TOPPING_PRICES[t] for t in selected_toppings)
    unit_price = drink_info["price"] + SIZE_PRICES[selected_size] + topping_cost
    item_total = unit_price * qty
    
    st.success(f"💰 Tạm tính món này: **{format_vnd(item_total)}** ({qty} ly x {format_vnd(unit_price)})")
    
    if st.button("🛒 THÊM VÀO HÓA ĐƠN", type="primary"):
        st.session_state.cart.append({
            "drink": selected_drink,
            "size": selected_size.split(" (")[0],
            "sugar": sugar_level,
            "ice": ice_level,
            "toppings": selected_toppings,
            "qty": qty,
            "unit_price": unit_price,
            "total_price": item_total,
            "note": note
        })
        st.toast(f"Đã thêm {qty}x {selected_drink} vào đơn!", icon="✅")

# === CỘT PHẢI: HÓA ĐƠN & IN BILL ===
with col_bill:
    st.subheader("2. Chi Tiết Hóa Đơn & Thanh Toán")
    
    c_cust, c_table, c_disc = st.columns([1.2, 1, 0.8])
    with c_cust:
        customer_name = st.text_input("Tên khách hàng:", placeholder="Khách lẻ")
    with c_table:
        table_num = st.text_input("Số bàn / Thẻ rung:", placeholder="Mang về")
    with c_disc:
        discount = st.number_input("Giảm giá (%):", min_value=0, max_value=100, value=0, step=5)

    if len(st.session_state.cart) == 0:
        st.info("Chưa có món nào trong hóa đơn. Vui lòng chọn món bên trái.")
    else:
        # Danh sách các món đã chọn kèm nút xóa từng món
        with st.expander("📝 Chỉnh sửa / Xóa món trong giỏ", expanded=True):
            for i, item in enumerate(st.session_state.cart):
                col_item_info, col_del = st.columns([4, 1])
                with col_item_info:
                    top_str = f" | Topping: {', '.join(item['toppings'])}" if item['toppings'] else ""
                    st.write(f"**{i+1}. {item['drink']}** (x{item['qty']}) - {item['size']}, {item['sugar']} đường, {item['ice']} đá{top_str} -> **{format_vnd(item['total_price'])}**")
                with col_del:
                    if st.button("❌", key=f"del_{i}", help="Xóa món này"):
                        st.session_state.cart.pop(i)
                        st.rerun()

        # Tạo nội dung Bill
        receipt_text, final_total = generate_receipt_text(
            st.session_state.cart, customer_name, table_num, discount
        )
        
        st.markdown(f"### 💵 TỔNG THANH TOÁN: :red[{format_vnd(final_total)}]")
        
        # Hiển thị khung xem trước hóa đơn
        st.markdown("**Xem trước bản in (Khổ K58/K80):**")
        st.markdown(f'<div class="bill-box">{receipt_text}</div>', unsafe_allow_html=True)
        
        st.write("")
        
        # Các nút xuất file và in
        btn_col1, btn_col2, btn_col3 = st.columns(3)
        
        with btn_col1:
            # Xuất file .txt để gửi qua phần mềm máy in nhiệt
            file_name = f"Bill_TraSua_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            st.download_button(
                label="📥 Tải File Bill (.txt)",
                data=receipt_text.encode("utf-8"),
                file_name=file_name,
                mime="text/plain"
            )
            
        with btn_col2:
            # Nút kích hoạt lệnh in trực tiếp của trình duyệt tới máy in
            if st.button("🖨️ In Hóa Đơn Ngay"):
                print_html = f"""
                <script>
                    var printWindow = window.open('', '', 'height=600,width=400');
                    printWindow.document.write('<html><head><title>In Hóa Đơn</title>');
                    printWindow.document.write('<style>body{{font-family: "Courier New", monospace; font-size: 13px; white-space: pre-wrap;}}</style>');
                    printWindow.document.write('</head><body>');
                    printWindow.document.write(`{receipt_text}`);
                    printWindow.document.write('</body></html>');
                    printWindow.document.close();
                    printWindow.focus();
                    printWindow.print();
                    printWindow.close();
                </script>
                """
                components.html(print_html, height=0, width=0)
                
        with btn_col3:
            if st.button("🗑️ Tạo Đơn Mới"):
                st.session_state.cart = []
                st.rerun()
