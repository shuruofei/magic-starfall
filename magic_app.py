import streamlit as st
import cv2
import numpy as np
import random
import time
import os

# ==========================================
# 🌸 AI 繁花如风魔法工坊 (终极融合版) 🌸
# ==========================================

st.title("🧙 AI 繁花如风魔法工坊 🌸")
st.write("欢迎来到哈理工信管人专属的特效生成器！")
st.write("上传你的静态图片，让场景仿佛有风吹过。")

st.sidebar.header("魔法参数设置")
wind_intensity = st.sidebar.slider("风力强度 (控制花海摆动幅度)", min_value=1.0, max_value=20.0, value=8.0)
petal_density = st.sidebar.slider("花瓣生成密度 (每次飘落数量)", min_value=1, max_value=15, value=6)

uploaded_file = st.file_uploader("👉 选择一张你的图片...", type=["jpg", "jpeg", "png"])

# 花瓣粒子类
class Petal:
    def __init__(self, textures_rgba, width):
        self.x = random.randint(0, width)
        self.y = random.randint(-100, 0)
        self.speed_y = random.uniform(2.0, 5.0)
        self.speed_x_base = random.uniform(-1.0, 1.0)
        self.scale = random.uniform(0.7, 1.3)
        self.texture_rgba = random.choice(textures_rgba)
        self.angle = random.randint(0, 360)
        self.rotate_speed = random.uniform(1.0, 4.0)
        self.alpha = random.uniform(0.6, 0.9)
        self.life = 1.0

    def fall(self, system_wind_force, height, width):
        self.y += self.speed_y
        self.x += self.speed_x_base + system_wind_force
        self.x += random.uniform(-0.5, 0.5)
        self.angle = (self.angle + self.rotate_speed) % 360
        if self.y > height * 0.8:
            self.life -= 0.02
        return self.life > 0.05 and self.y < height + 50 and -50 < self.x < width + 50

if uploaded_file is not None:
    st.image(uploaded_file, caption='上传的原始图片', use_column_width=True)
    
    if st.button('✨ 开始生成魔法视频 ✨'):
        # 1. 准备进度条和状态提示
        progress_text = "正在唤醒魔法引擎..."
        my_bar = st.progress(0, text=progress_text)
        status_text = st.empty()
        
        # 2. 读取用户上传的图片并转换为 OpenCV 格式
        file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
        img = cv2.imdecode(file_bytes, 1)
        
        # 强行偶数化防报错
        height, width, _ = img.shape
        width = width - (width % 2)
        height = height - (height % 2)
        img = cv2.resize(img, (width, height))
        
        status_text.info("正在绘制真彩花瓣纹理...")
        petal_colors = [(196, 174, 253), (240, 203, 230), (226, 219, 216)]
        petal_textures_rgba = []
        for color in petal_colors:
            size_h, size_w = 16, 10
            petal_rgba = np.zeros((size_h, size_w, 4), dtype=np.uint8)
            cv2.ellipse(petal_rgba, (size_w // 2, size_h // 2), (size_w // 2 - 1, size_h // 2 - 2), 0, 0, 360, (*color, 255), -1)
            petal_rgba = cv2.GaussianBlur(petal_rgba, (3,3), 0)
            petal_textures_rgba.append(petal_rgba)

        # 3. 准备视频录像机 (生成 mp4 方便网页播放)
        output_filename = "magic_output.mp4"
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_filename, fourcc, 30.0, (width, height))
        
        petals = []
        total_frames = 150 # 生成 5 秒的视频，加快网页响应速度
        
        status_text.warning("魔法大厨正在逐帧渲染，请耐心等待...")
        
        # 4. 开始逐帧渲染
        for i in range(total_frames):
            distorted_frame = img.copy()
            
            # --- 地上花海扭曲 (根据用户滑块 wind_intensity 调整) ---
            ground_region_y_start = int(height * 0.65)
            ground_region = distorted_frame[ground_region_y_start:, :]
            gh, gw = ground_region.shape[:2]
            grid_y, grid_x = np.indices((gh, gw), dtype=np.float32)
            
            sway_magnitude = wind_intensity # 使用用户的风力参数
            wave1 = sway_magnitude * np.sin(grid_x / 50.0 + i / 5.0)
            wave2 = sway_magnitude * 0.5 * np.cos(grid_y / 30.0 - i / 8.0)
            height_fade = (grid_y / gh)
            
            distorted_grid_x = grid_x + (wave1 + wave2) * height_fade
            distorted_grid_y = grid_y + (sway_magnitude * 0.3 * np.sin(grid_x / 100.0 + i / 10.0)) * height_fade
            distorted_ground = cv2.remap(ground_region, distorted_grid_x, distorted_grid_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            distorted_frame[ground_region_y_start:, :] = distorted_ground
            frame = distorted_frame.copy()

            # --- 生成和更新花瓣 (根据用户滑块 petal_density 调整) ---
            if random.random() < 0.95:
                for _ in range(random.randint(int(petal_density/2), petal_density)):
                    petals.append(Petal(petal_textures_rgba, width)) 

            system_wind_force = (wind_intensity / 8.0) * np.sin(i / 20.0) 
            overlay = frame.copy()
            petals = [p for p in petals if p.fall(system_wind_force, height, width)]

            for p in petals:
                tex_rgba = p.texture_rgba.copy()
                if p.scale != 1.0:
                    target_size = (int(16 * p.scale), int(10 * p.scale))
                    if target_size[0] > 0 and target_size[1] > 0:
                        tex_rgba = cv2.resize(tex_rgba, target_size)
                    else: continue
                tex_h, tex_w = tex_rgba.shape[:2]
                current_x, current_y = int(p.x - tex_w / 2), int(p.y - tex_h / 2)
                
                if current_y < 0 or current_y + tex_h >= height or current_x < 0 or current_x + tex_w >= width:
                    continue
                    
                M = cv2.getRotationMatrix2D((tex_w / 2, tex_h / 2), p.angle, 1.0)
                rotated_tex_rgba = cv2.warpAffine(tex_rgba, M, (tex_w, tex_h), borderMode=cv2.BORDER_CONSTANT, borderValue=(0,0,0,0))
                
                target_roi = overlay[current_y:current_y+tex_h, current_x:current_x+tex_w]
                petal_rgb = rotated_tex_rgba[:, :, :3]
                petal_mask = rotated_tex_rgba[:, :, 3] / 255.0 
                p_alpha = p.alpha * p.life
                
                for c in range(3):
                    combined_mask = petal_mask * p_alpha
                    target_roi[:, :, c] = (target_roi[:, :, c] * (1.0 - combined_mask) + petal_rgb[:, :, c] * combined_mask).astype(np.uint8)

            frame = overlay
            out.write(frame)
            
            # 更新进度条
            progress_percent = int(((i + 1) / total_frames) * 100)
            my_bar.progress(progress_percent, text=f"正在施展魔法... 渲染进度: {progress_percent}%")

        out.release()
        
        # 5. 渲染完成，在网页上展示结果！
        status_text.success("🎉 魔法施展完毕！请欣赏你的杰作！")
        
        # 提供视频下载按钮
        with open(output_filename, "rb") as file:
            btn = st.download_button(
                label="📥 点击下载高清魔法视频",
                data=file,
                file_name="my_magic_starfall.mp4",
                mime="video/mp4"
            )
        
        # 尝试在网页内直接播放
        st.video(output_filename)