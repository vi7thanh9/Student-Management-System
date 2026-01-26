from flask import Flask, render_template_string, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from datetime import date, datetime
import os

app = Flask(__name__)
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'sms_final_v2.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'khoa_bi_mat_123'

db = SQLAlchemy(app)
# 1. DATABASE MODELS 
teacher_courses = db.Table('teacher_courses',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id')),
    db.Column('course_id', db.Integer, db.ForeignKey('courses.id'))
)

student_courses = db.Table('student_courses',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id')),
    db.Column('course_id', db.Integer, db.ForeignKey('courses.id'))
)

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    code = db.Column(db.String(20), unique=True)
    extra_info = db.Column(db.String(50))
    
    teaching = db.relationship('Course', secondary=teacher_courses, backref='teachers')
    studying = db.relationship('Course', secondary=student_courses, backref='students')

class Course(db.Model):
    __tablename__ = 'courses'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    credits = db.Column(db.Integer, nullable=False)
    semester = db.Column(db.String(20), nullable=False) 

class Score(db.Model):
    __tablename__ = 'scores'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'))
    value = db.Column(db.Float, nullable=False)
    student = db.relationship('User', backref='scores')
    course = db.relationship('Course', backref='scores')

class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'))
    status = db.Column(db.String(20), default='Absent') 
    date_log = db.Column(db.DateTime, default=datetime.utcnow)
    
    student = db.relationship('User', backref='attendances')
    course = db.relationship('Course', backref='attendances')

class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# 2. GIAO DIỆN HTML (STYLE & LAYOUT)

STYLE = """
<style>
    body { font-family: 'Segoe UI', Arial, sans-serif; margin: 0; background-color: #f4f6f9; display: flex; height: 100vh; }
    .sidebar { width: 260px; background: #2c3e50; color: #fff; display: flex; flex-direction: column; }
    .sidebar h2 { text-align: center; padding: 20px 0; background: #1a252f; margin: 0; font-size: 18px; }
    .sidebar a { padding: 15px 20px; color: #b8c7ce; text-decoration: none; border-bottom: 1px solid #34495e; display: block; }
    .sidebar a:hover { background: #34495e; color: #fff; padding-left: 25px; transition: 0.3s;}
    .content { flex: 1; padding: 30px; overflow-y: auto; }
    .header { background: #fff; padding: 15px; border-radius: 5px; margin-bottom: 20px; border-left: 5px solid #3498db; display: flex; justify-content: space-between; align-items: center;}
    .container { background: #fff; padding: 25px; border-radius: 5px; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }
    
    input, select, textarea { padding: 8px; border: 1px solid #ddd; border-radius: 4px; width: 100%; box-sizing: border-box; margin-bottom: 10px; }
    button { padding: 8px 15px; background: #27ae60; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; }
    button.btn-danger { background: #e74c3c; }
    button.btn-warning { background: #f39c12; }
    button.btn-info { background: #3498db; }
    
    table { width: 100%; border-collapse: collapse; margin-top: 20px; }
    th, td { padding: 10px; border: 1px solid #eee; text-align: left; }
    th { background: #34495e; color: white; }
    
    .msg { color: #27ae60; background: #eafaf1; padding: 10px; border-left: 4px solid #27ae60; margin-bottom: 15px; display: block; }
    .err { color: #c0392b; background: #fdedec; padding: 10px; border-left: 4px solid #c0392b; margin-bottom: 15px; display: block; }
    .tag { padding: 2px 6px; border-radius: 4px; font-size: 12px; font-weight: bold; }
    .tag-hk { background: #d6eaf8; color: #2980b9; }
</style>
"""

HTML_LAYOUT = """
<!DOCTYPE html>
<html>
<head><title>Hệ thống Đào tạo</title>""" + STYLE + """</head>
<body>
    <div class="sidebar">
        <h2>QUẢN LÝ ĐÀO TẠO</h2>
        <a href="/dashboard">🏠 Trang chủ</a>
        {% if role == 'Admin' %}
            <a href="/admin/users">👥 QL Người dùng</a>
            <a href="/admin/courses">📚 QL Môn học (Kì học)</a>
            <a href="/admin/assign">👉 Phân công & Đăng ký</a>
            <a href="/admin/notify">📢 Đăng thông báo</a>
        {% endif %}
        {% if role == 'Teacher' %}
            <a href="/teacher/list">📋 Xem danh sách lớp</a>
            <a href="/teacher/scores">✍️ Nhập điểm thi</a>
            <a href="/teacher/attendance">📅 Điểm danh (Attendance)</a>
            <a href="/teacher/report">🖨️ Xuất báo cáo</a>
        {% endif %}
        {% if role == 'Student' %}
            <a href="/student/scores">📊 Xem điểm thi</a>
            <a href="/student/attendance">📅 Xem điểm danh</a>
        {% endif %}
        <a href="/logout" style="background:#c0392b; margin-top:auto;">🚪 Đăng xuất</a>
    </div>
    <div class="content">
        <div class="header">
            <h3>HỆ THỐNG QUẢN LÝ</h3>
            <span>Xin chào, <b>{{ name }}</b> ({{ role }})</span>
        </div>
        <div class="container">{{ content | safe }}</div>
    </div>
</body>
</html>
"""

HTML_LOGIN = """
<!DOCTYPE html>
<html>
<head><title>Login</title>""" + STYLE + """</head>
<body style="display:flex; justify-content:center; align-items:center;">
    <div style="background:white; padding:40px; border-radius:8px; width:350px; text-align:center; box-shadow:0 5px 15px rgba(0,0,0,0.1);">
        <h2 style="color:#2c3e50;">ĐĂNG NHẬP</h2>
        {% if error %}<p class="err">{{ error }}</p>{% endif %}
        <form method="POST">
            <input name="username" placeholder="Tên đăng nhập" required>
            <input type="password" name="password" placeholder="Mật khẩu" required>
            <button type="submit" style="width:100%">LOGIN</button>
        </form>
    </div>
</body>
</html>
"""

# 3. CONTROLLERS

@app.route('/', methods=['GET', 'POST'])
def login():
    if 'user_id' in session: return redirect(url_for('dashboard'))
    error = None
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and user.password == request.form['password']:
            session['user_id'] = user.id
            session['role'] = user.role
            session['name'] = user.full_name
            return redirect(url_for('dashboard'))
        else: error = "Sai thông tin đăng nhập!"
    return render_template_string(HTML_LOGIN, error=error)

@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session: return redirect(url_for('login'))
    notis = Notification.query.order_by(Notification.created_at.desc()).all()
    noti_html = "<h2>🔔 Bảng tin Thông báo</h2>"
    if not notis: noti_html += "<p>Chưa có thông báo nào.</p>"
    for n in notis:
        noti_html += f"<div style='border-bottom:1px solid #eee; padding:10px 0'><b style='color:#c0392b'>{n.title}</b><br>{n.content}<br><i style='font-size:12px; color:#aaa'>{n.created_at.strftime('%Y-%m-%d')}</i></div>"
    return render_template_string(HTML_LAYOUT, role=session['role'], name=session['name'], content=noti_html)

# --- ADMIN: USER ---
@app.route('/admin/users', methods=['GET', 'POST'])
def manage_users():
    if session.get('role') != 'Admin': return redirect(url_for('dashboard'))
    msg = None
    if request.method == 'POST':
        try:
            db.session.add(User(username=request.form['username'], password=request.form['password'],
                                full_name=request.form['full_name'], role=request.form['role'],
                                code=request.form['code'], extra_info=request.form['extra']))
            db.session.commit()
            msg = "<span class='msg'>Thêm thành công!</span>"
        except: msg = "<span class='err'>Lỗi: Username hoặc Mã số đã tồn tại!</span>"
    
    users = User.query.filter(User.role != 'Admin').all()
    rows = ''.join([f"<tr><td>{u.role}</td><td>{u.code}</td><td>{u.full_name}</td><td>{u.username}</td><td>{u.extra_info}</td></tr>" for u in users])
    form = """<h2>Quản lý Người dùng</h2>""" + (msg if msg else "") + """
    <form method="POST" style="background:#ecf0f1; padding:15px; display:flex; gap:10px; flex-wrap:wrap;">
        <select name="role" style="width:150px"><option value="Student">Sinh viên</option><option value="Teacher">Giảng viên</option></select>
        <input name="code" placeholder="Mã số" required style="flex:1">
        <input name="username" placeholder="Username" required style="flex:1">
        <input name="password" placeholder="Password" required style="flex:1">
        <input name="full_name" placeholder="Họ tên" required style="flex:1">
        <input name="extra" placeholder="Lớp/Khoa" required style="flex:1">
        <button>Thêm Mới</button>
    </form>
    <table><tr><th>Vai trò</th><th>Mã Số</th><th>Họ tên</th><th>Username</th><th>Lớp/Khoa</th></tr>""" + rows + """</table>"""
    return render_template_string(HTML_LAYOUT, role=session['role'], name=session['name'], content=form)

# --- ADMIN: COURSE (CÓ KÌ HỌC + UPDATE + DELETE) ---
@app.route('/admin/courses', methods=['GET', 'POST'])
def manage_courses():
    if session.get('role') != 'Admin': return redirect(url_for('dashboard'))
    msg = None
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            try:
                db.session.add(Course(code=request.form['code'], name=request.form['name'], 
                                      credits=request.form['credits'], semester=request.form['semester']))
                db.session.commit()
                msg = "<span class='msg'>Thêm môn thành công!</span>"
            except Exception as e:
                db.session.rollback()
                msg = f"<span class='err'>Lỗi: {str(e)}</span>"
        elif action == 'delete':
            cid = request.form['course_id']
            c = Course.query.get(cid)
            if not c:
                msg = "<span class='err'>Môn học không tồn tại!</span>"
            else:
                db.session.delete(c)
                db.session.commit()
                msg = "<span class='msg'>Đã xóa môn học!</span>"
        elif action == 'update':
            cid = request.form['course_id']
            c = Course.query.get(cid)
            c.name = request.form['name']
            credits = int(request.form['credits'])
            if credits <= 0:
                raise ValueError("Credits must be positive")
            c.semester = request.form['semester']
            db.session.commit()
            msg = "<span class='msg'>Đã cập nhật thông tin môn học!</span>"

    courses = Course.query.all()
    rows = ""
    for c in courses:
        rows += f"""<tr>
            <form method="POST">
            <td><input type="hidden" name="course_id" value="{c.id}">{c.code}</td>
            <td><input name="name" value="{c.name}"></td>
            <td><input name="credits" value="{c.credits}" type="number" style="width:50px"></td>
            <td><input name="semester" value="{c.semester}" style="width:100px"></td>
            <td>
                <button name="action" value="update" class="btn-warning" style="padding:5px 10px">Lưu</button>
                <button name="action" value="delete" class="btn-danger" style="padding:5px 10px" onclick="return confirm('Xóa môn này?')">Xóa</button>
            </td>
            </form>
        </tr>"""

    form = """<h2>Quản lý Môn học & Kì học</h2>""" + (msg if msg else "") + """
    <form method="POST" style="background:#ecf0f1; padding:15px; display:flex; gap:10px;">
        <input type="hidden" name="action" value="add">
        <input name="code" placeholder="Mã môn" required>
        <input name="name" placeholder="Tên môn" required>
        <input name="credits" type="number" placeholder="Số TC" required>
        <input name="semester" placeholder="Kì học (VD: HK1-2026)" required>
        <button>Thêm Mới</button>
    </form>
    <table><tr><th>Mã</th><th>Tên môn</th><th>Số TC</th><th>Kì học</th><th>Hành động (Sửa/Xóa)</th></tr>""" + rows + """</table>"""
    return render_template_string(HTML_LAYOUT, role=session['role'], name=session['name'], content=form)

# --- ADMIN: NOTIFY ---
@app.route('/admin/notify', methods=['GET', 'POST'])
def notify():
    if session.get('role') != 'Admin': return redirect(url_for('dashboard'))
    msg = None
    if request.method == 'POST':
        db.session.add(Notification(title=request.form['title'], content=request.form['content']))
        db.session.commit()
        msg = "<span class='msg'>Đã đăng thông báo!</span>"
    html = """<h2>Đăng Thông báo</h2>""" + (msg if msg else "") + """<form method="POST"><label>Tiêu đề:</label><input name="title" required><label>Nội dung:</label><textarea name="content" rows="5" required></textarea><button class="btn-info">Đăng</button></form>"""
    return render_template_string(HTML_LAYOUT, role=session['role'], name=session['name'], content=html)

# --- ADMIN: ASSIGN ---
@app.route('/admin/assign', methods=['GET', 'POST'])
def assign():
    if session.get('role') != 'Admin': return redirect(url_for('dashboard'))
    msg = None
    if request.method == 'POST':
        user = User.query.get(int(request.form['user_id']))
        course = Course.query.get(int(request.form['course_id']))
        type_assign = request.form['type']
        if type_assign == 'teacher':
            if course not in user.teaching: user.teaching.append(course); msg = "<span class='msg'>Đã phân công!</span>"
            else: msg = "<span class='err'>Đã phân công rồi!</span>"
        else:
            if course not in user.studying: user.studying.append(course); msg = "<span class='msg'>Đã đăng ký!</span>"
            else: msg = "<span class='err'>Đã đăng ký rồi!</span>"
        db.session.commit()
    
    # Chuẩn bị danh sách
    teachers = User.query.filter_by(role='Teacher').all()
    students = User.query.filter_by(role='Student').all()
    courses = Course.query.all()
    
    html = """<h2>Phân công & Đăng ký</h2>""" + (msg if msg else "") + """
    <div style="display:flex; gap:20px;">
        <div style="flex:1; background:#fff3cd; padding:15px; border-radius:5px;">
            <h3>Phân công GV</h3>
            <form method="POST"><input type="hidden" name="type" value="teacher">
                <label>Giảng viên:</label><select name="user_id">""" + ''.join([f'<option value="{u.id}">{u.full_name}</option>' for u in teachers]) + """</select>
                <label>Môn học (Kèm kì):</label><select name="course_id">""" + ''.join([f'<option value="{c.id}">{c.name} ({c.semester})</option>' for c in courses]) + """</select>
                <button class="btn-warning">Phân công</button>
            </form>
        </div>
        <div style="flex:1; background:#d4edda; padding:15px; border-radius:5px;">
            <h3>Đăng ký cho SV</h3>
            <form method="POST"><input type="hidden" name="type" value="student">
                <label>Sinh viên:</label><select name="user_id">""" + ''.join([f'<option value="{u.id}">{u.full_name}</option>' for u in students]) + """</select>
                <label>Môn học (Kèm kì):</label><select name="course_id">""" + ''.join([f'<option value="{c.id}">{c.name} ({c.semester})</option>' for c in courses]) + """</select>
                <button>Đăng ký</button>
            </form>
        </div>
    </div>"""
    return render_template_string(HTML_LAYOUT, role=session['role'], name=session['name'], content=html)

# --- TEACHER: VIEW LIST ---
@app.route('/teacher/list')
def teacher_list():
    if session.get('role') != 'Teacher': return redirect(url_for('dashboard'))
    teacher = User.query.get(session['user_id'])
    html = "<h2>📋 Danh sách Sinh viên theo Lớp</h2>"
    for course in teacher.teaching:
        html += f"<div style='background:#f8f9fa; padding:10px; margin-bottom:15px; border-left:4px solid #3498db'><h3>{course.name} <span class='tag tag-hk'>{course.semester}</span></h3><ul>"
        if not course.students: html += "<li>Chưa có sinh viên.</li>"
        for sv in course.students:
            html += f"<li><b>{sv.code}</b> - {sv.full_name}</li>"
        html += "</ul></div>"
    return render_template_string(HTML_LAYOUT, role=session['role'], name=session['name'], content=html)

# --- TEACHER: ATTENDANCE 
@app.route('/teacher/attendance', methods=['GET', 'POST'])
def teacher_attendance():
    if session.get('role') != 'Teacher': return redirect(url_for('dashboard'))
    teacher = User.query.get(session['user_id'])
    msg = None
    selected_course_id = request.args.get('course_id')
    
    if request.method == 'POST':
        c_id = int(request.form['course_id_submit'])
        course_obj = Course.query.get(c_id)
        count = 0
        for sv in course_obj.students:
            status = request.form.get(f'status_{sv.id}') # Present/Absent
            # Lưu vào bảng Attendance
            att = Attendance.query.filter_by(student_id=sv.id, course_id=c_id).first()
            from datetime import date
            today = date.today()
            att = Attendance.query.filter(
                Attendance.student_id == sv.id,
                Attendance.course_id == c_id,
                db.func.date(Attendance.date_log) == today
            ).first()
            if att:
    # Đã điểm danh hôm nay → không ghi đè
                pass
            else:
                db.session.add(
                Attendance(
                    student_id=sv.id,
                    course_id=c_id,
                    status=status,
                    date_log=datetime.utcnow()
                )
            )
            count += 1
        db.session.commit()
        msg = f"<span class='msg'>Đã lưu điểm danh cho {count} sinh viên!</span>"
        selected_course_id = str(c_id)

    rows = ""
    if selected_course_id:
        course_obj = Course.query.get(int(selected_course_id))
        for sv in course_obj.students:
            att = Attendance.query.filter_by(student_id=sv.id, course_id=int(selected_course_id)).first()
            curr_status = att.status if att else 'Absent'
            checked_p = 'checked' if curr_status == 'Present' else ''
            checked_a = 'checked' if curr_status == 'Absent' else ''
            rows += f"""<tr>
                <td>{sv.code}</td><td>{sv.full_name}</td>
                <td>
                    <label><input type='radio' name='status_{sv.id}' value='Present' {checked_p}> <span style='color:green'>Có mặt</span></label>
                    <label><input type='radio' name='status_{sv.id}' value='Absent' {checked_a}> <span style='color:red'>Vắng</span></label>
                </td>
            </tr>"""

    html = f"""<h2>Điểm danh (Attendance)</h2> {msg if msg else ''}
    <form method="GET"><select name="course_id" onchange="this.form.submit()" style="width:300px"><option value="">-- Chọn môn --</option>
    {''.join([f'<option value="{c.id}" {"selected" if str(c.id)==str(selected_course_id) else ""}>{c.name} ({c.semester})</option>' for c in teacher.teaching])}
    </select></form>"""
    if selected_course_id:
        html += f"""<br><form method="POST"><input type="hidden" name="course_id_submit" value="{selected_course_id}"><table><tr><th>Mã SV</th><th>Họ Tên</th><th>Trạng thái</th></tr>{rows}</table><br><button>Lưu Điểm Danh</button></form>"""
    return render_template_string(HTML_LAYOUT, role=session['role'], name=session['name'], content=html)

# --- TEACHER: REPORT ---
@app.route('/teacher/report')
def teacher_report():
    if session.get('role') != 'Teacher': return redirect(url_for('dashboard'))
    teacher = User.query.get(session['user_id'])
    html = "<h2>🖨️ Báo cáo Tổng kết</h2><button onclick='window.print()' class='btn-info'>In Báo Cáo</button><br><br>"
    for course in teacher.teaching:
        html += f"<table border='1' width='100%'><thead><tr style='background:#ddd'><th colspan='3'>MÔN: {course.name} - {course.semester}</th></tr><tr><th>Mã SV</th><th>Họ Tên</th><th>Điểm</th></tr></thead><tbody>"
        if not course.students: html += "<tr><td colspan='3'>Chưa có dữ liệu</td></tr>"
        for sv in course.students:
            s = Score.query.filter_by(student_id=sv.id, course_id=course.id).first()
            val = s.value if s else "Chưa chấm"
            html += f"<tr><td>{sv.code}</td><td>{sv.full_name}</td><td><b>{val}</b></td></tr>"
        html += "</tbody></table><br>"
    return render_template_string(HTML_LAYOUT, role=session['role'], name=session['name'], content=html)

# --- TEACHER: SCORES (VALIDATE) ---
@app.route('/teacher/scores', methods=['GET', 'POST'])
def teacher_scores():
    if session.get('role') != 'Teacher': return redirect(url_for('dashboard'))
    teacher = User.query.get(session['user_id'])
    msg = None
    selected_course_id = request.args.get('course_id')
    
    if request.method == 'POST':
        c_id = int(request.form['course_id_submit'])
        course_obj = Course.query.get(c_id)
        has_error = False
        for sv in course_obj.students:
            raw_val = request.form.get(f'score_{sv.id}')
            if raw_val and raw_val.strip():
                try:
                    val = float(raw_val)
                    if val < 0 or val > 10: msg = f"<span class='err'>Lỗi: Điểm {val} không hợp lệ!</span>"; has_error = True; break
                except: pass
        if not has_error:
            for sv in course_obj.students:
                raw_val = request.form.get(f'score_{sv.id}')
                if raw_val and raw_val.strip():
                    val = float(raw_val)
                    s = Score.query.filter_by(student_id=sv.id, course_id=c_id).first()
                    if s: s.value = val
                    else: db.session.add(Score(student_id=sv.id, course_id=c_id, value=val))
            db.session.commit(); msg = f"<span class='msg'>Đã lưu điểm!</span>"
        selected_course_id = str(c_id)

    rows = ""
    if selected_course_id:
        course_obj = Course.query.get(int(selected_course_id))
        for sv in course_obj.students:
            s = Score.query.filter_by(student_id=sv.id, course_id=int(selected_course_id)).first()
            val = s.value if s else ""
            rows += f"<tr><td>{sv.code}</td><td>{sv.full_name}</td><td><input type='number' step='0.1' min='0' max='10' name='score_{sv.id}' value='{val}' style='width:80px; text-align:center'></td></tr>"

    html = f"""<h2>Nhập điểm thi</h2> {msg if msg else ''}
    <form method="GET"><select name="course_id" onchange="this.form.submit()" style="width:300px"><option value="">-- Chọn môn --</option>
    {''.join([f'<option value="{c.id}" {"selected" if str(c.id)==str(selected_course_id) else ""}>{c.name} ({c.semester})</option>' for c in teacher.teaching])}
    </select></form>"""
    if selected_course_id:
        html += f"""<br><form method="POST"><input type="hidden" name="course_id_submit" value="{selected_course_id}"><table><tr><th>Mã SV</th><th>Họ Tên</th><th>Điểm</th></tr>{rows}</table><br><button>Lưu điểm</button></form>"""
    return render_template_string(HTML_LAYOUT, role=session['role'], name=session['name'], content=html)

# --- STUDENT: SCORE & ATTENDANCE ---
@app.route('/student/scores')
def student_scores():
    if session.get('role') != 'Student': return redirect(url_for('dashboard'))
    me = User.query.get(session['user_id'])
    rows = ""
    for c in me.studying:
        s = Score.query.filter_by(student_id=me.id, course_id=c.id).first()
        val = s.value if s else "Chưa chấm"
        rows += f"<tr><td>{c.semester}</td><td>{c.name}</td><td>{c.credits}</td><td><b>{val}</b></td></tr>"
    html = f"""<h2>Kết quả học tập</h2><table><tr><th>Kì học</th><th>Môn học</th><th>TC</th><th>Điểm</th></tr>{rows}</table>"""
    return render_template_string(HTML_LAYOUT, role=session['role'], name=session['name'], content=html)

@app.route('/student/attendance')
def student_attendance():
    if session.get('role') != 'Student': return redirect(url_for('dashboard'))
    me = User.query.get(session['user_id'])
    rows = ""
    for c in me.studying:
        att = Attendance.query.filter_by(student_id=me.id, course_id=c.id).first()
        status = att.status if att else "Chưa điểm danh"
        color = "green" if status == "Present" else "red" if status == "Absent" else "black"
        status_text = "Có mặt" if status == "Present" else "Vắng" if status == "Absent" else "N/A"
        rows += f"<tr><td>{c.name}</td><td>{c.semester}</td><td style='color:{color}; font-weight:bold'>{status_text}</td></tr>"
    html = f"""<h2>Theo dõi Điểm danh</h2><table><tr><th>Môn học</th><th>Kì học</th><th>Trạng thái</th></tr>{rows}</table>"""
    return render_template_string(HTML_LAYOUT, role=session['role'], name=session['name'], content=html)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        if not User.query.filter_by(username='admin').first():
            db.session.add(User(
                username='admin',
                password='123',
                full_name='Admin',
                role='Admin',
                code='AD01'
            ))
            db.session.commit()

    app.run(host="0.0.0.0", port=5000)  
