# 🤖 Discord Bot สำหรับรันบน Render (Python + เล่นเพลงได้)

โปรเจกต์นี้คือ Discord Bot ที่พัฒนาด้วยภาษา Python (`discord.py`) ซึ่งถูกออกแบบมาให้สามารถทำงานบน **Render (Free Tier)** ได้โดยไม่ดับ โดยใช้เทคนิคการเปิด Web Server ขนาดเล็กด้วย Flask ในการตอบรับการเช็กความเคลื่อนไหว (Ping) จากบริการภายนอก เช่น UptimeRobot หรือ cron-job.org **พร้อมทั้งปรับแต่งความสามารถในการเล่นเพลงในห้องเสียง (Voice Channel) ด้วยการดาวน์โหลด ffmpeg อัตโนมัติในตอน Build!**

---

## 📁 โครงสร้างไฟล์ในโปรเจกต์
- [main.py](file:///home/paipu/Project/Bot_Discord/main.py) - ไฟล์หลักสำหรับการทำงานของบอทและมีระบบเล่นเพลง (รองรับการเล่น, ข้าม, หยุด, คิวเพลง ทั้งคำสั่งทั่วไปและ Slash Command)
- [keep_alive.py](file:///home/paipu/Project/Bot_Discord/keep_alive.py) - ไฟล์สร้าง Web Server เพื่อตรวจสอบความมีชีวิตของบอท (Health Check)
- [build.sh](file:///home/paipu/Project/Bot_Discord/build.sh) - สคริปต์สำหรับการติดตั้งไลบรารีและดาวน์โหลดไฟล์ static ffmpeg บน Render
- [requirements.txt](file:///home/paipu/Project/Bot_Discord/requirements.txt) - รายการไลบรารีที่จำเป็น (รวมถึง `discord.py[voice]` และ `yt-dlp`)
- [.gitignore](file:///home/paipu/Project/Bot_Discord/.gitignore) - ใช้ยกเว้นไฟล์ไม่พึงประสงค์ (เช่น cache หรือไฟล์ ffmpeg ที่ดาวน์โหลดมาทดสอบ) ขึ้น GitHub

---

## 🛠️ ขั้นตอนการตั้งค่าบอทใน Discord Developer Portal

1. เข้าไปที่ [Discord Developer Portal](https://discord.com/developers/applications)
2. กด **New Application** ตั้งชื่อบอทของคุณ แล้วกด **Create**
3. ไปที่เมนู **Bot** (แถบด้านซ้าย)
   - กด **Reset Token** และคัดลอก (Copy) Token เก็บไว้ (นี่คือ `DISCORD_TOKEN`)
   - เลื่อนลงมาที่หัวข้อ **Privileged Gateway Intents**
   - เปิดสวิตช์ (Enable) ทั้ง 3 ตัว:
     - [x] Presence Intent
     - [x] Server Members Intent
     - [x] Message Content Intent *(สำคัญมาก สำหรับคำสั่งที่ขึ้นต้นด้วย `!`)*
   - กด **Save Changes**
4. ไปที่เมนู **OAuth2** -> **URL Generator** (แถบด้านซ้าย)
   - ในช่อง **Scopes** ให้เลือก `bot` และ `applications.commands`
   - ในช่อง **Bot Permissions** ให้เลือกสิทธิ์ที่ต้องการ (แนะนำเลือก `Administrator` สำหรับทดสอบ หรืออย่างน้อย `Send Messages`, `Read Message History/View Channels`, `Connect`, `Speak`)
   - เลื่อนลงไปล่างสุด คัดลอกลิงก์ในช่อง **Generated URL** แล้วเปิดในแท็บใหม่เพื่อเชิญบอทเข้า Discord Server ของคุณ

---

## 🎵 คำสั่งสำหรับเล่นเพลง (รองรับทั้งแบบพิมพ์นำหน้าด้วย `!` และ Slash Command `/`)

| คำสั่งทั่วไป | Slash Command | รายละเอียด |
| :--- | :--- | :--- |
| `!join` | `/join` | ให้บอทเข้าห้องเสียงที่คุณกำลังเชื่อมต่ออยู่ |
| `!play <ชื่อเพลง/ลิงก์ YouTube>` | `/play <ชื่อเพลง/ลิงก์ YouTube>` | เล่นเพลงจากลิงก์ หรือค้นหาตามชื่อเพลงบน YouTube (และต่อคิวอัตโนมัติหากมีเพลงกำลังเล่นอยู่) |
| `!pause` | `/pause` | หยุดเล่นเพลงชั่วคราว |
| `!resume` | `/resume` | เล่นเพลงต่อจากที่หยุดไว้ |
| `!skip` | `/skip` | ข้ามเพลงปัจจุบันเพื่อเล่นเพลงในคิวถัดไป |
| `!stop` | `/stop` | หยุดเพลงทั้งหมด, ล้างคิวเพลงทั้งหมด และสั่งให้บอทออกจากห้องเสียง |

*หมายเหตุ: บอทมีระบบ auto-disconnect หากปล่อยบอททิ้งไว้ในห้องเสียงโดยไม่มีการเล่นเพลงนานเกิน 5 นาที บอทจะออกจากห้องเสียงโดยอัตโนมัติเพื่อเป็นการประหยัดทรัพยากร*

---

## 📤 การเตรียมโปรเจกต์ขึ้น GitHub

เนื่องจาก Render ดึงโค้ดจาก GitHub ไปติดตั้ง ให้ทำตามขั้นตอนดังนี้:

1. สร้าง Repository ใหม่บน GitHub (ตั้งค่าเป็น **Public** หรือ **Private** ก็ได้)
2. เปิด Terminal ในโฟลเดอร์โปรเจกต์นี้ แล้วรันคำสั่ง:
   ```bash
   git add .
   git commit -m "Update music capability and ffmpeg build script"
   git branch -M main
   git remote add origin <URL_REPOSITORY_บน_GITHUBของคุณ>
   git push -u origin main
   ```

---

## 🚀 วิธีตั้งค่าและรันบน Render

1. สมัครใช้งานหรือลงชื่อเข้าใช้ที่ [Render](https://render.com/)
2. กดปุ่ม **New +** แล้วเลือก **Web Service**
3. เชื่อมต่อบัญชี GitHub ของคุณและเลือก Repository ของบอทที่เพิ่งอัปโหลดขึ้นไป
4. ตั้งค่าหน้าจอดังนี้:
   - **Name**: ตั้งชื่อเว็บเซอร์วิสของคุณ (เช่น `my-music-discord-bot`)
   - **Language**: `Python`
   - **Branch**: `main`
   - **Region**: เลือกโซนใกล้เคียง (เช่น `Singapore`)
   - **Build Command**: `chmod +x build.sh && ./build.sh` *(สำคัญ: ต้องใช้คำสั่งนี้เพื่อดาวน์โหลด ffmpeg ด้วย)*
   - **Start Command**: `python main.py`
   - **Instance Type**: เลือก `Free`
5. เลื่อนลงมาด้านล่าง กดปุ่ม **Advanced** เพื่อตั้งค่า **Environment Variables** (ตัวแปรสภาพแวดล้อม):
   - เพิ่มคีย์ `DISCORD_TOKEN` = `<Token ของบอทที่คุณคัดลอกมา>`
   - เพิ่มคีย์ `PYTHON_VERSION` = `3.10.0`
6. กดปุ่ม **Create Web Service**

Render จะใช้สคริปต์ `build.sh` เพื่อดาวน์โหลด ffmpeg เวอร์ชัน static ที่เข้ากันได้กับระบบปฏิบัติการของ Render ทำให้บอทสามารถสตรีมเสียงเพลงลงใน Discord Voice Channel ได้ทันที!

---

## ⚡ วิธีป้องกันไม่ให้บอทใน Render ดับ (Free Tier Keep Alive)

เนื่องจาก Render Free Tier จะเข้าสู่โหมดหลับ (Sleep) หากไม่มีการเรียกใช้งาน HTTP นานเกิน 15 นาที เราจึงใช้ตัวช่วยในการ Ping ไปที่ URL ของบอท

1. คัดลอก URL ของ Web Service ของคุณบน Render (เช่น `https://my-music-discord-bot.onrender.com`)
2. สมัครใช้บริการเช็กเว็บฟรี เช่น **[cron-job.org](https://cron-job.org/)** (แนะนำ: ฟรีและตั้งค่าได้ง่ายมาก) หรือ **[UptimeRobot](https://uptimerobot.com/)**
3. สร้าง Job/Monitor ใหม่:
   - **URL**: วางลิงก์เว็บเซอร์วิสของคุณลงไป
   - **Execution Interval**: ตั้งเวลาให้ Ping ทุกๆ **5 ถึง 10 นาที** (เพื่อไม่ให้บอทหลับ)
4. เพียงเท่านี้ บอทของคุณก็จะทำงานตลอด 24 ชั่วโมง โดยไม่ถูก Render สั่งปิดการทำงาน!
