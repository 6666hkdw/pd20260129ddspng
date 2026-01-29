import streamlit as st
from PIL import Image, UnidentifiedImageError
import io
import zipfile
import os
import re

# --- 1. 页面基础配置 ---
st.set_page_config(
    page_title="DDS/PNG 转换工厂 (加密版)", 
    layout="centered",
    menu_items={
        'About': "这是一个带有访问密码的安全图像转换工具。"
    }
)

# --- 2. 密码验证系统 (核心修改) ---
# 定义正确的密码
CORRECT_PASSWORD = "pd202601297741"

# 初始化登录状态
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False

def check_password():
    if st.session_state.password_input == CORRECT_PASSWORD:
        st.session_state.authenticated = True
        del st.session_state.password_input # 登录成功后清除输入框缓存
    else:
        st.session_state.authenticated = False

# 如果没有登录，显示登录界面
if not st.session_state.authenticated:
    st.title("🔒 请登录")
    st.text_input("请输入访问密码：", type="password", key="password_input", on_change=check_password)
    
    if st.session_state.get('password_input') and not st.session_state.authenticated:
        st.error("密码错误，拒绝访问。")
        
    st.stop() # 🛑 只要没登录，代码就停在这里，不加载下面的功能

# ==========================================
#      👇 下面是登录成功后才会显示的内容 👇
# ==========================================

# --- 安全配置 ---
MAX_FILE_SIZE_MB = 10       
MAX_TOTAL_FILES = 50        
ALLOWED_EXTENSIONS = {'.png', '.dds'}

# --- 安全函数 ---
def sanitize_filename(filename):
    name = re.sub(r'[^\w\-_\. ]', '_', filename)
    return name

st.title("🛡️ 安全图像转换工厂")
st.success("✅ 已验证身份") # 登录成功提示

# --- 侧边栏 ---
st.sidebar.header("参数设置")
quality = st.sidebar.slider("PNG 压缩质量", 1, 100, 50)
if st.sidebar.button("退出登录"):
    st.session_state.authenticated = False
    st.rerun()

# --- 上传区域 ---
uploaded_files = st.file_uploader(
    f"限制：单图<{MAX_FILE_SIZE_MB}MB | 最多{MAX_TOTAL_FILES}张", 
    type=['png', 'dds'], 
    accept_multiple_files=True
)

if uploaded_files:
    if len(uploaded_files) > MAX_TOTAL_FILES:
        st.error(f"⚠️ 警告：一次最多只能上传 {MAX_TOTAL_FILES} 张图片！")
        st.stop()

    zip_buffer = io.BytesIO()
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    success_count = 0
    error_log = []

    with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zf:
        for i, uploaded_file in enumerate(uploaded_files):
            if uploaded_file.size > MAX_FILE_SIZE_MB * 1024 * 1024:
                error_log.append(f"{uploaded_file.name}: 文件过大")
                continue

            safe_name = sanitize_filename(uploaded_file.name)
            name_no_ext, ext = os.path.splitext(safe_name)
            ext = ext.lower()

            try:
                img = Image.open(uploaded_file)
                img_byte_arr = io.BytesIO()

                if ext == '.png':
                    img.save(img_byte_arr, format='DDS')
                    zf.writestr(f"{name_no_ext}.dds", img_byte_arr.getvalue())
                    success_count += 1
                elif ext == '.dds':
                    img.save(img_byte_arr, format='PNG', quality=quality, optimize=True)
                    zf.writestr(f"{name_no_ext}.png", img_byte_arr.getvalue())
                    success_count += 1
            
            except UnidentifiedImageError:
                error_log.append(f"{safe_name}: 格式错误或文件损坏")
            except Exception as e:
                error_log.append(f"{safe_name}: 转换失败")
                print(f"后台日志: {e}")

            progress_bar.progress((i + 1) / len(uploaded_files))
            status_text.text(f"处理中: {safe_name}")

    if error_log:
        with st.expander("⚠️ 查看失败文件"):
            for err in error_log:
                st.write(err)

    if success_count > 0:
        st.success(f"处理完成！成功 {success_count} 张")
        st.download_button(
            label="📦 下载转换包 (ZIP)",
            data=zip_buffer.getvalue(),
            file_name="converted_secure.zip",
            mime="application/zip",
            type="primary"
        )