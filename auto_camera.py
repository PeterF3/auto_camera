import cv2
import smtplib
import time
import os
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from email.mime.text import MIMEText

# 确保numpy已导入
try:
    import numpy as np
except ImportError:
    print("错误：需要安装numpy库")
    print("请运行: pip install numpy")
    sys.exit(1)

def improve_image_quality(image):
    """
    优化图像质量：调整亮度、对比度，并进行锐化
    """
    try:
        # 转换为YUV色彩空间来调整亮度
        yuv = cv2.cvtColor(image, cv2.COLOR_BGR2YUV)
        
        # 调整亮度和对比度
        yuv[:,:,0] = cv2.equalizeHist(yuv[:,:,0])
        
        # 转换回BGR
        improved = cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR)
        
        # 应用锐化滤波器
        kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
        sharpened = cv2.filter2D(improved, -1, kernel)
        
        return sharpened
    except Exception as e:
        print(f"图像优化失败: {e}")
        return image

def take_high_quality_photo():
    """
    拍摄高质量照片，优化低光环境
    """
    cap = None
    try:
        # 尝试多个摄像头索引
        for camera_index in [0, 1, 2]:
            cap = cv2.VideoCapture(camera_index)
            time.sleep(1)  # 等待摄像头初始化
            
            if cap.isOpened():
                print(f"成功打开摄像头 {camera_index}")
                break
            else:
                if cap is not None:
                    cap.release()
        else:
            print("错误：未找到可用的摄像头")
            return None
        
        # 设置摄像头参数以改善图像质量
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)  # 设置分辨率
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
        cap.set(cv2.CAP_PROP_BRIGHTNESS, 0.6)    # 提高亮度
        cap.set(cv2.CAP_PROP_CONTRAST, 0.6)      # 提高对比度
        cap.set(cv2.CAP_PROP_SATURATION, 0.5)    # 提高饱和度
        cap.set(cv2.CAP_PROP_GAIN, 0.5)          # 提高增益
        
        # 等待更长时间让摄像头适应环境
        print("正在调整摄像头参数...")
        time.sleep(3)
        
        # 拍摄多张照片并选择最好的一张
        best_frame = None
        max_brightness = 0
        
        for i in range(5):  # 拍摄5张
            ret, frame = cap.read()
            if ret:
                # 计算图像平均亮度
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                brightness = gray.mean()
                
                print(f"照片 {i+1} 亮度: {brightness}")
                
                if brightness > max_brightness:
                    max_brightness = brightness
                    best_frame = frame.copy()
                
                time.sleep(0.5)  # 每次拍摄间隔
        
        if best_frame is not None:
            print(f"选择亮度最高的照片: {max_brightness}")
            
            # 如果照片太暗，强制应用亮度增强
            if max_brightness < 80:
                print("检测到低光环境，应用强制亮度增强")
                # 提高亮度和对比度
                alpha = 1.5  # 对比度控制 (1.0-3.0)
                beta = 50    # 亮度控制 (0-100)
                best_frame = cv2.convertScaleAbs(best_frame, alpha=alpha, beta=beta)
            
            # 应用图像质量优化
            improved_frame = improve_image_quality(best_frame)
            
            # 创建图片文件夹路径
            pictures_folder = os.path.join(os.path.expanduser("~"), "Pictures")
            auto_camera_folder = os.path.join(pictures_folder, "AutoCamera")
            
            # 如果文件夹不存在则创建
            if not os.path.exists(auto_camera_folder):
                os.makedirs(auto_camera_folder)
            
            # 保存照片到图片文件夹
            filename = f"photo_{time.strftime('%Y%m%d_%H%M%S')}.jpg"
            file_path = os.path.join(auto_camera_folder, filename)
            
            # 设置JPEG质量参数（0-100，越高越好）
            encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), 90]
            cv2.imwrite(file_path, improved_frame, encode_params)
            
            print(f"高质量照片已保存: {file_path}")
            return file_path
        else:
            print("错误：未能拍摄到任何照片")
            return None
            
    except Exception as e:
        print(f"拍照过程中发生错误: {e}")
        return None
    finally:
        if cap is not None:
            cap.release()

def send_email(photo_path, recipient_email):
    """
    将照片通过邮件发送到指定邮箱
    """
    # ==================== 配置你的邮箱信息 ====================
    smtp_server = "smtp.qq.com"    # 例如QQ邮箱为 smtp.qq.com
    port = 587                     # 常见端口587或465
    sender_email = "your_email@qq.com"  # 你的发件邮箱
    password = "your_authorization_code"   # 你的邮箱授权码，注意不是登录密码
    # =====================================================
    
    # 创建邮件
    msg = MIMEMultipart()
    msg['Subject'] = f"电脑开机照片 {time.strftime('%Y-%m-%d %H:%M:%S')}"
    msg['From'] = sender_email
    msg['To'] = recipient_email

    # 邮件正文
    text = MIMEText(f"电脑于 {time.strftime('%Y-%m-%d %H:%M:%S')} 开机时自动拍摄的照片。", 'plain', 'utf-8')
    msg.attach(text)
    
    try:
        # 添加照片附件
        with open(photo_path, 'rb') as f:
            img = MIMEImage(f.read())
            # 为附件命名
            img.add_header('Content-Disposition', 'attachment', filename=os.path.basename(photo_path))
            msg.attach(img)
        
        # 发送邮件
        server = smtplib.SMTP(smtp_server, port)
        server.starttls()  # 启用安全连接
        server.login(sender_email, password)
        server.send_message(msg)
        server.quit()
        print("照片发送成功！")
        return True
        
    except Exception as e:
        print(f"邮件发送失败: {e}")
        return False

def main():
    """
    主函数：控制整个拍照和发送流程
    """
    print("=== 自动拍照程序开始运行 ===")
    
    # 拍照
    photo_file = take_high_quality_photo()
    
    if photo_file:
        # 发送邮件
        # 将 recipient@example.com 替换为你的目标邮箱
        mobile_email = "your_phone@139.com"  # 替换为你的手机邮箱
        send_success = send_email(photo_file, mobile_email)
        
        # 可选：发送成功后删除本地照片以节省空间
        # if send_success:
        #     os.remove(photo_file)
        #     print("本地临时照片已删除")
    else:
        print("拍照失败，程序退出")

if __name__ == "__main__":
    main()