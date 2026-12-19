import os
import streamlit as st
from datetime import datetime
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from supabase import create_client, Client

# --- CẤU HÌNH TRANG ---
st.set_page_config(
    page_title="POS Trà Sữa - Hệ Thống Tính Tiền",
    page_icon="🧋",
    layout="wide"
)

# --- CẤU HÌNH GEMINI AI ---
GEMINI_MODEL = "gemini-3.5-flash-lite"


def get_secret(name):
    """Lấy giá trị từ Streamlit Secrets hoặc biến môi trường."""
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, "")


# --- KẾT NỐI SUPABASE ---
@st.cache_resource
def init_supabase() -> Client | None:
    url = get_secret("SUPABASE_URL")
    key = get_secret("SUPABASE_KEY")
    if url and key:
        try:
            return create_client(url, key)
        except Exception as e:
            st.error(f"Lỗi kết nối Supabase: {e}")
    return None


supabase = init_supabase()


def get_api_key():
    if st.session_state.get("custom_api_key"):
        return st.session_state.custom_api_key
    return get_secret("GOOGLE_API_KEY")


def get_ai_client():
    api_key = get_api_key()
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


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

# --- MENU MẶC ĐỊNH (Dùng khi Supabase chưa có dữ liệu hoặc chưa kết nối) ---
DEFAULT_MENU = {
    "Trà Sữa Trân Châu Đường Đen": {
        "id": None,
        "price": 35000,
        "image": "https://images.unsplash.com/photo-1558857563-b371033873b8?w=500&q=80"
    },
    "Trà Đào Cam Sả": {
        "id": None,
        "price": 32000,
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTSTMNVBwx3AgEPcIA3yVIrhoNK2lg5xYNx5URLIMvc3g&s=10"
    },
    "Matcha Latte Kem Cheese": {
        "id": None,
        "price": 42000,
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTO8dXgZR-_WuQho0GZCpPregn7Lf2XooGYXm5leARb8A&s=10"
    },
    "Trà Sữa Ô Long Nhài": {
        "id": None,
        "price": 30000,
        "image": "https://phache.com.vn/upload/images/oolong-sua.jpg"
    },
    "Hồng Trà Macchiato": {
        "id": None,
        "price": 36000,
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcT7zU-ooGVhUAKsUw3xJPrLsQqMEqy9t57KH-FgB3i9tF9s9zh2yD6JbsE&s=10"
    },
    "Cà Phê Muối": {
        "id": None,
        "price": 25000,
        "image": "https://simexcodl.com.vn/wp-content/uploads/2024/01/ca-phe-muoi-4.jpg"
    },
    "Cà Phê Trứng": {
        "id": None,
        "price": 25000,
        "image": "https://blog.dktcdn.net/files/cafe-trung-2.jpg"
    }
}

DEFAULT_IMAGE = "https://images.unsplash.com/photo-1558857563-b371033873b8?w=500&q=80"


def load_menu_from_supabase():
    """Tải danh sách món từ bảng products trên Supabase."""
    if not supabase:
        return DEFAULT_MENU.copy()
    try:
        res = supabase.table("products").select("*").eq("is_available", True).execute()
        if res.data:
            menu_dict = {}
            for row in res.data:
                name = row["name"]
                # Giữ ảnh từ DEFAULT_MENU nếu trùng tên và bảng chưa có cột image
                img = row.get("image") or DEFAULT_MENU.get(name, {}).get("image", DEFAULT_IMAGE)
                menu_dict[name] = {
                    "id": row.get("id"),
                    "price": int(row.get("price", 0)),
                    "image": img
                }
            return menu_dict
    except Exception as e:
        st.sidebar.warning(f"Không tải được menu từ Supabase: {e}")
    return DEFAULT_MENU.copy()


def save_order_to_supabase(cart, customer_name, table_num, discount_percent):
    """Lưu hóa đơn và chi tiết món vào Supabase."""
    if not supabase:
        return False, "Chưa kết nối Supabase!"
    try:
        subtotal = sum(item["total_price"] for item in cart)
        discount_amount = int(subtotal * (discount_percent / 100))
        final_total = subtotal - discount_amount

        # 1. Lưu vào bảng orders
        order_data = {
            "customer_name": customer_name if customer_name else "Khách lẻ",
            "table_or_buzzer": table_num if table_num else "Mang về",
            "discount_percent": discount_percent,
            "subtotal": subtotal,
            "total_amount": final_total,
            "status": "paid"
        }
        order_res = supabase.table("orders").insert(order_data).execute()
        order_id = order_res.data[0]["id"]

        # 2. Lưu từng món vào bảng order_items
        items_payload = []
        for item in cart:
            # Ghép thông tin tùy chọn vào tên món để lưu đầy đủ chi tiết
            details = [item["size"], f"{item['sugar']} đường", f"{item['ice']} đá"]
            if item["toppings"]:
                details.append(f"Topping: {', '.join(item['toppings'])}")
            if item["note"]:
                details.append(f"Note: {item['note']}")
            full_name = f"{item['drink']} ({' | '.join(details)})"

            items_payload.append({
                "order_id": order_id,
                "product_id": item.get("product_id"),
                "product_name": full_name,
                "unit_price": item["unit_price"],
                "quantity": item["qty"],
                "line_total": item["total_price"]
            })

        supabase.table("order_items").insert(items_payload).execute()
        return True, order_id
    except Exception as e:
        return False, str(e)


# --- KHỞI TẠO DỮ LIỆU SESSION STATE ---
if "menu" not in st.session_state:
    st.session_state.menu = load_menu_from_supabase()

if "cart" not in st.session_state:
    st.session_state.cart = []

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = [
        {
            "role": "assistant",
            "content": "Xin chào! Tôi là trợ lý AI của **Tiệm Trà Sữa Hinie**. Bạn cần tư vấn món cho khách, tính nhẩm combo hay tóm tắt tin nhắn đặt hàng?"
        }
    ]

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


def build_pos_system_prompt():
    menu_lines = [
        f"- {name}: {format_vnd(info['price'])}"
        for name, info in st.session_state.menu.items()
    ]
    size_lines = [f"- {k}: +{format_vnd(v)}" for k, v in SIZE_PRICES.items()]
    topping_lines = [f"- {k}: +{format_vnd(v)}" for k, v in TOPPING_PRICES.items()]

    cart_summary = "Giỏ hàng hiện tại đang trống."
    if st.session_state.cart:
        items_str = [
            f"{item['qty']}x {item['drink']} ({item['size']}, {item['sugar']} đường, {item['ice']} đá, topping: {', '.join(item['toppings']) if item['toppings'] else 'không'}) = {format_vnd(item['total_price'])}"
            for item in st.session_state.cart
        ]
        cart_summary = "Các món đang có trong hóa đơn hiện tại:\n" + "\n".join(items_str)

    return f"""Bạn là trợ lý AI bán hàng (POS Assistant) thân thiện, nhanh nhẹn của quán 'Tiệm Trà Sữa Hinie'.
Nhiệm vụ của bạn là hỗ trợ nhân viên thu ngân:
1. Tư vấn đồ uống, gợi ý topping phù hợp với khẩu vị khách hàng dựa trên thực đơn của quán.
2. Tính nhanh giá tiền, gợi ý combo hoặc tách đơn từ tin nhắn đặt hàng dài của khách.
3. Giải đáp thông tin về các món đang có trong giỏ hàng hiện tại.

THỰC ĐƠN HIỆN TẠI CỦA QUÁN:
{chr(10).join(menu_lines)}

BẢNG GIÁ SIZE:
{chr(10).join(size_lines)}

BẢNG GIÁ TOPPING:
{chr(10).join(topping_lines)}

TRẠNG THÁI ĐƠN HÀNG:
{cart_summary}

Quy tắc trả lời: Trả lời ngắn gọn, rõ ràng bằng tiếng Việt, định dạng tiền tệ VNĐ dễ đọc (ví dụ: 35.000đ). Không bịa đặt món không có trong thực đơn."""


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


# --- SIDEBAR: CẤU HÌNH API & QUẢN LÝ MENU ---
with st.sidebar:
    st.header("🗄️ Trạng Thái Database")
    if supabase:
        st.success("✅ Đã kết nối Supabase.")
        if st.button("🔄 Làm mới Menu từ Supabase"):
            st.session_state.menu = load_menu_from_supabase()
            st.rerun()
    else:
        st.warning("⚠️ Chưa cấu hình `SUPABASE_URL` / `SUPABASE_KEY`.")

    st.divider()
    st.header("🤖 Cấu Hình Gemini AI")
    if not get_secret("GOOGLE_API_KEY"):
        custom_key = st.text_input(
            "Nhập Google API Key:",
            type="password",
            placeholder="AIzaSy...",
            help="Dùng khi chưa cấu hình GOOGLE_API_KEY trong Streamlit Secrets hoặc biến môi trường."
        )
        if custom_key:
            st.session_state.custom_api_key = custom_key
    else:
        st.success("✅ Đã kết nối GOOGLE_API_KEY từ hệ thống.")

    st.caption(f"Model đang dùng: `{GEMINI_MODEL}`")
    st.divider()

    st.header("⚙️ Quản Lý Menu")
    st.caption("Thêm món mới (tự động lưu lên Supabase nếu đã kết nối).")

    with st.form("add_menu_form", clear_on_submit=True):
        new_name = st.text_input("Tên món nước mới")
        new_price = st.number_input("Giá gốc (VNĐ)", min_value=5000, step=1000, value=30000)
        new_img_url = st.text_input("Link hình ảnh (URL)", placeholder="https://...")
        submitted = st.form_submit_button("➕ Thêm vào Menu")

        if submitted:
            if new_name and new_img_url:
                new_id = None
                if supabase:
                    try:
                        res = supabase.table("products").insert({
                            "name": new_name,
                            "price": new_price,
                            "category": "Đồ uống",
                            "is_available": True
                        }).execute()
                        new_id = res.data[0]["id"]
                    except Exception as e:
                        st.error(f"Lỗi khi lưu lên Supabase: {e}")

                st.session_state.menu[new_name] = {
                    "id": new_id,
                    "price": new_price,
                    "image": new_img_url
                }
                st.success(f"Đã thêm '{new_name}' vào thực đơn!")
            else:
                st.error("Vui lòng nhập đầy đủ tên món và đường link ảnh.")

    st.divider()
    st.info("💡 **Mẹo lấy link ảnh Google:** Chuột phải vào ảnh trên Google Hình Ảnh -> Chọn **Sao chép địa chỉ hình ảnh** -> Dán vào ô trên.")

# --- GIAO DIỆN CHÍNH ---
st.title("🧋 HỆ THỐNG TÍNH TIỀN QUÁN TRÀ SỮA")

tab_pos, tab_chat, tab_history = st.tabs([
    "🧾 Màn Hình Thu Ngân (POS)",
    "💬 Trợ Lý AI Tư Vấn & Đặt Món",
    "📊 Lịch Sử Đơn Hàng"
])

# ==========================================
# TAB 1: MÀN HÌNH POS TÍNH TIỀN
# ==========================================
with tab_pos:
    col_order, col_bill = st.columns([1.3, 1], gap="large")

    # === CỘT TRÁI: CHỌN MÓN & TÙY CHỈNH ===
    with col_order:
        st.subheader("1. Chọn Đồ Uống & Tùy Chỉnh")

        selected_drink = st.selectbox(
            "Chọn loại nước:",
            options=list(st.session_state.menu.keys())
        )

        drink_info = st.session_state.menu[selected_drink]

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

        selected_toppings = st.multiselect(
            "Chọn Topping thêm:",
            options=list(TOPPING_PRICES.keys()),
            format_func=lambda x: f"{x} (+{format_vnd(TOPPING_PRICES[x])})"
        )

        note = st.text_input("Ghi chú cho pha chế (nếu có):", placeholder="Ví dụ: Ít ngọt, lấy ống hút lớn...")

        topping_cost = sum(TOPPING_PRICES[t] for t in selected_toppings)
        unit_price = drink_info["price"] + SIZE_PRICES[selected_size] + topping_cost
        item_total = unit_price * qty

        st.success(f"💰 Tạm tính món này: **{format_vnd(item_total)}** ({qty} ly x {format_vnd(unit_price)})")

        if st.button("🛒 THÊM VÀO HÓA ĐƠN", type="primary"):
            st.session_state.cart.append({
                "product_id": drink_info.get("id"),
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

            receipt_text, final_total = generate_receipt_text(
                st.session_state.cart, customer_name, table_num, discount
            )

            st.markdown(f"### 💵 TỔNG THANH TOÁN: :red[{format_vnd(final_total)}]")

            st.markdown("**Xem trước bản in (Khổ K58/K80):**")
            st.markdown(f'<div class="bill-box">{receipt_text}</div>', unsafe_allow_html=True)

            st.write("")

            # Nút Lưu hóa đơn vào Supabase
            if st.button("💾 LƯU HÓA ĐƠN VÀO HỆ THỐNG (SUPABASE)", type="primary"):
                ok, result = save_order_to_supabase(
                    st.session_state.cart, customer_name, table_num, discount
                )
                if ok:
                    st.success(f"✅ Đã lưu hóa đơn thành công! (Mã đơn: `{result}`)")
                    st.toast("Đã lưu đơn hàng vào Supabase!", icon="🎉")
                else:
                    st.error(f"❌ Lỗi lưu hóa đơn: {result}")

            btn_col1, btn_col2, btn_col3 = st.columns(3)

            with btn_col1:
                file_name = f"Bill_TraSua_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                st.download_button(
                    label="📥 Tải Bill (.txt)",
                    data=receipt_text.encode("utf-8"),
                    file_name=file_name,
                    mime="text/plain"
                )

            with btn_col2:
                if st.button("🖨️ In Hóa Đơn"):
                    print_html = f"""
                    <!-- {datetime.now().timestamp()} -->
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

# ==========================================
# TAB 2: CHATBOT TRỢ LÝ GEMINI AI
# ==========================================
with tab_chat:
    col_chat_main, col_chat_tools = st.columns([2.2, 1], gap="large")

    with col_chat_tools:
        st.subheader("⚡ Gợi Ý Nhanh")
        st.caption("Bấm để hỏi nhanh trợ lý AI:")

        quick_prompts = [
            "Gợi ý 3 món thanh mát, ít béo cho khách",
            "Gợi ý combo trà sữa + topping ngon nhất quán",
            "Kiểm tra và tóm tắt đơn hàng hiện tại trong giỏ",
            "Tư vấn món cà phê đặc trưng của quán"
        ]

        selected_quick_prompt = None
        for qp in quick_prompts:
            if st.button(f"💡 {qp}", key=f"qp_{qp}"):
                selected_quick_prompt = qp

        st.divider()
        if st.button("🧹 Xóa lịch sử trò chuyện"):
            st.session_state.chat_messages = [
                {
                    "role": "assistant",
                    "content": "Đã làm mới cuộc trò chuyện. Tôi có thể giúp gì cho bạn?"
                }
            ]
            st.rerun()

    with col_chat_main:
        st.subheader("💬 Trợ Lý Bán Hàng Hinie AI")

        ai_client = get_ai_client()
        if not ai_client:
            st.warning("⚠️ Chưa tìm thấy `GOOGLE_API_KEY`. Vui lòng cấu hình trong `.streamlit/secrets.toml`, biến môi trường, hoặc nhập trực tiếp ở thanh bên trái (Sidebar) để kích hoạt Chatbot.")

        chat_container = st.container(height=460)
        with chat_container:
            for msg in st.session_state.chat_messages:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

        user_input = st.chat_input("Hỏi về món, tính nhẩm combo, hoặc dán tin nhắn đặt hàng của khách...")
        prompt_to_send = selected_quick_prompt or user_input

        if prompt_to_send:
            st.session_state.chat_messages.append({"role": "user", "content": prompt_to_send})
            with chat_container:
                with st.chat_message("user"):
                    st.markdown(prompt_to_send)

                with st.chat_message("assistant"):
                    if not ai_client:
                        err_msg = "❌ Vui lòng cung cấp `GOOGLE_API_KEY` để sử dụng tính năng Chatbot."
                        st.error(err_msg)
                        st.session_state.chat_messages.append({"role": "assistant", "content": err_msg})
                    else:
                        with st.spinner("Trợ lý đang suy nghĩ..."):
                            try:
                                history_contents = [
                                    types.Content(
                                        role="user" if m["role"] == "user" else "model",
                                        parts=[types.Part.from_text(text=m["content"])]
                                    )
                                    for m in st.session_state.chat_messages
                                ]

                                response = ai_client.models.generate_content(
                                    model=GEMINI_MODEL,
                                    contents=history_contents,
                                    config=types.GenerateContentConfig(
                                        system_instruction=build_pos_system_prompt(),
                                        temperature=0.5,
                                    )
                                )
                                reply_text = response.text
                                st.markdown(reply_text)
                                st.session_state.chat_messages.append({"role": "assistant", "content": reply_text})
                            except Exception as e:
                                err_msg = f"⚠️ Lỗi khi gọi Gemini API: `{e}`"
                                st.error(err_msg)
                                st.session_state.chat_messages.append({"role": "assistant", "content": err_msg})

# ==========================================
# TAB 3: LỊCH SỬ ĐƠN HÀNG (TỪ SUPABASE)
# ==========================================
with tab_history:
    st.subheader("📊 Lịch Sử Đơn Hàng Đã Lưu")
    if not supabase:
        st.warning("Vui lòng cấu hình `SUPABASE_URL` và `SUPABASE_KEY` trong Secrets để xem lịch sử đơn hàng.")
    else:
        if st.button("🔄 Tải lại danh sách đơn hàng"):
            st.rerun()
        try:
            orders_res = supabase.table("orders").select("*").order("created_at", desc=True).limit(50).execute()
            orders = orders_res.data
            if not orders:
                st.info("Chưa có đơn hàng nào được lưu trong hệ thống.")
            else:
                for order in orders:
                    created_str = order["created_at"][:19].replace("T", " ")
                    title = f"🧾 {order['customer_name']} | {order['table_or_buzzer']} | **{format_vnd(order['total_amount'])}** — _{created_str}_"
                    with st.expander(title):
                        st.write(f"**Mã đơn:** `{order['id']}`")
                        st.write(f"**Tạm tính:** {format_vnd(order['subtotal'])} | **Giảm giá:** {order['discount_percent']}% | **Tổng:** {format_vnd(order['total_amount'])}")
                        items_res = supabase.table("order_items").select("*").eq("order_id", order["id"]).execute()
                        if items_res.data:
                            st.markdown("**Chi tiết món:**")
                            for it in items_res.data:
                                st.write(f"- {it['quantity']}x {it['product_name']} — {format_vnd(it['line_total'])}")
        except Exception as e:
            st.error(f"Lỗi khi tải lịch sử đơn hàng: {e}")
