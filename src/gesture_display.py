"""手势显示模块 - 工业级仿生机器人手 (真 3D OpenGL 引擎)"""

import math
from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import Qt, QTimer, QPoint
from PyQt5.QtGui import QPainter, QFont, QColor, QPen

try:
    from PyQt5.QtWidgets import QOpenGLWidget
    from OpenGL.GL import *
    from OpenGL.GLU import *
    HAS_OPENGL = True
except ImportError:
    HAS_OPENGL = False


if not HAS_OPENGL:
    class GestureDisplayWidget(QWidget):
        def __init__(self):
            super().__init__()
            self.setMinimumSize(450, 550)
            
        def set_gesture_data(self, data: list): pass
        def get_gesture_data(self) -> list: return [0.0] * 5
        def paintEvent(self, event):
            p = QPainter(self)
            p.fillRect(self.rect(), QColor("#0B0F19"))
            p.setPen(QColor("#00E5FF"))
            p.setFont(QFont("Consolas", 12))
            p.drawText(self.rect(), Qt.AlignCenter, "需安装 PyOpenGL 才能开启真 3D 引擎:\npip install PyOpenGL")
else:
    class GestureDisplayWidget(QOpenGLWidget):
        """全结构仿生机器人手 - 包含完整手心、手背与指尖圆弧"""

        def __init__(self):
            super().__init__()
            self.setMinimumSize(450, 550)
            
            self.finger_data = [0.0] * 5
            self._anim_data = [0.0] * 5
            
            # 默认视角：微仰视，以便清楚看到丰满的【手心】结构
            self.camera_rot_x = -15.0
            self.camera_rot_y = -35.0
            self.camera_z = -230.0
            self.last_mouse_pos = QPoint()
            self._time_phase = 0.0

            self._timer = QTimer(self)
            self._timer.timeout.connect(self._tick)
            self._timer.start(16)

            # 机器人解剖学比例：(基准半径, 各节长度)
            self.anatomy = {
                0: {"radius": 8.0, "lengths": [32, 25]},             # 拇指
                1: {"radius": 7.0, "lengths": [35, 25, 20]},         # 食指
                2: {"radius": 7.5, "lengths": [38, 28, 22]},         # 中指
                3: {"radius": 6.8, "lengths": [34, 24, 18]},         # 无名指
                4: {"radius": 6.0, "lengths": [26, 18, 15]},         # 小指
            }

        def set_gesture_data(self, data: list):
            if len(data) == 5:
                self.finger_data = [max(0.0, min(1.0, float(x))) for x in data]

        def get_gesture_data(self) -> list:
            return self.finger_data.copy()

        def _tick(self):
            speed = 0.15
            for i in range(5):
                diff = self.finger_data[i] - self._anim_data[i]
                if abs(diff) > 0.001:
                    self._anim_data[i] += diff * speed
            self._time_phase += 0.05
            self.update()

        # ---------- 鼠标交互控制 ----------
        def mousePressEvent(self, event):
            self.last_mouse_pos = event.pos()

        def mouseMoveEvent(self, event):
            dx = event.x() - self.last_mouse_pos.x()
            dy = event.y() - self.last_mouse_pos.y()
            self.camera_rot_x += dy * 0.5
            self.camera_rot_y += dx * 0.5
            self.last_mouse_pos = event.pos()
            self.update()

        def wheelEvent(self, event):
            self.camera_z += event.angleDelta().y() * 0.15
            self.update()

        # ---------- OpenGL 初始化 ----------
        def initializeGL(self):
            glEnable(GL_DEPTH_TEST)
            glEnable(GL_LIGHTING)
            glEnable(GL_LIGHT0)
            glEnable(GL_COLOR_MATERIAL)
            
            # 设置光照，凸显白色陶瓷装甲的质感
            glMaterialfv(GL_FRONT, GL_SPECULAR, (0.8, 0.8, 0.8, 1.0))
            glMaterialf(GL_FRONT, GL_SHININESS, 50.0)
            glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
            glShadeModel(GL_SMOOTH)

            self.quadric = gluNewQuadric()
            gluQuadricNormals(self.quadric, GLU_SMOOTH)

        def resizeGL(self, w, h):
            glViewport(0, 0, w, h)

        def paintGL(self):
            glClearColor(0.05, 0.06, 0.08, 1.0)
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
            
            glEnable(GL_DEPTH_TEST)
            glEnable(GL_LIGHTING)
            self._draw_3d_scene()
            
            glDisable(GL_DEPTH_TEST)
            glDisable(GL_LIGHTING)
            
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)
            self._draw_hud(p)
            p.end()

        # ---------- 3D 核心渲染管线 ----------
        def _draw_3d_scene(self):
            glMatrixMode(GL_PROJECTION)
            glLoadIdentity()
            gluPerspective(45.0, self.width() / max(1, self.height()), 0.1, 1000.0)

            glMatrixMode(GL_MODELVIEW)
            glLoadIdentity()
            
            glTranslatef(0.0, 0.0, self.camera_z)
            glRotatef(self.camera_rot_x, 1.0, 0.0, 0.0)
            glRotatef(self.camera_rot_y, 0.0, 1.0, 0.0)

            # 光源：前上方打光
            glLightfv(GL_LIGHT0, GL_POSITION, (0.0, 150.0, 100.0, 1.0))

            self._draw_hologram_grid()

            # 1. 绘制完整的机器人手掌与手腕
            self._draw_complete_palm()

            # 2. 绘制五根机械手指 (起点坐标x,y,z, 侧向张开角, 结构参数, 当前弯曲数据)
            # 拇指连接在大鱼际基座上
            self._draw_robotic_finger((40, -5, 5),   50, self.anatomy[0], self._anim_data[0]) 
            # 四指连接在手掌前端
            self._draw_robotic_finger((24, 0, 40),    5, self.anatomy[1], self._anim_data[1]) 
            self._draw_robotic_finger((8, 0, 43),     0, self.anatomy[2], self._anim_data[2]) 
            self._draw_robotic_finger((-8, 0, 40),   -5, self.anatomy[3], self._anim_data[3]) 
            self._draw_robotic_finger((-24, 0, 36), -15, self.anatomy[4], self._anim_data[4]) 

        # ---------- 机器人身体部件构造 ----------
        def _draw_complete_palm(self):
            """绘制完整且充满体积感的机器人手掌 (包含手心防滑垫、手背装甲、拇指基座)"""
            
            # --- 手腕关节 ---
            glPushMatrix()
            glTranslatef(0, 0, -25)
            self._draw_servo_joint(14, 35, False) # 粗壮的腕部横向伺服电机
            glPopMatrix()

            # --- 手掌核心模块 (中掌) ---
            glPushMatrix()
            glTranslatef(0, 0, 12)
            
            # 手背部的白色装甲板
            glColor3f(0.85, 0.88, 0.90) 
            glPushMatrix()
            glTranslatef(0, 6, 0)
            self._draw_box(60, 8, 55) # 宽, 厚, 长
            glPopMatrix()

            # 手心部分的黑色防滑橡胶/碳纤维层
            glColor3f(0.12, 0.14, 0.15) 
            glPushMatrix()
            glTranslatef(0, -5, 2)
            self._draw_box(56, 12, 50)
            
            # 手心中心的能量发光条 (模拟传感器或掌心炮)
            glDisable(GL_LIGHTING)
            glColor3f(0.0, 0.8, 1.0)
            glTranslatef(0, -6.1, 0) # 贴在手心最底部
            self._draw_box(15, 0.5, 15)
            glEnable(GL_LIGHTING)
            glPopMatrix()
            
            glPopMatrix()

            # --- 大鱼际 (拇指独立基座) ---
            # 真实的手掌，拇指并不是长在侧面的，而是有一个朝向掌心倾斜的斜坡基座
            glPushMatrix()
            glTranslatef(35, -5, 0) # 移到右侧偏下方
            glRotatef(45, 0, 1, 0)  # 向前侧方旋转
            glRotatef(20, 0, 0, 1)  # 向掌心内扣
            
            glColor3f(0.85, 0.88, 0.90) # 基座白色装甲
            self._draw_box(20, 16, 28)
            
            glColor3f(0.15, 0.15, 0.15) # 基座底部手心防滑垫
            glPushMatrix()
            glTranslatef(0, -8, 0)
            self._draw_box(18, 4, 26)
            glPopMatrix()
            
            glPopMatrix()

        def _draw_robotic_finger(self, base_pos, splay_angle, struct, bend_val):
            """绘制机器人手指正向动力学链"""
            glPushMatrix()
            glTranslatef(*base_pos)
            glRotatef(splay_angle, 0, 1, 0)
            
            # 拇指的运动轨迹特殊，需要略微向掌心内收对指
            is_thumb = (len(struct["lengths"]) == 2)
            if is_thumb:
                glRotatef(-20, 0, 0, 1)

            radius = struct["radius"]
            lengths = struct["lengths"]
            
            # 单片机极限弯曲角度：单关节最大约90度
            angle = bend_val * 90.0
            is_warn = bend_val > 0.8

            for i, length in enumerate(lengths):
                # 1. 关节：带发光环的横向伺服电机
                self._draw_servo_joint(radius * 1.2, radius * 2.4, is_warn)
                
                # 向下（向手心）弯曲
                glRotatef(angle, 1.0, 0.0, 0.0)
                
                # 2. 机械指骨：双层包裹结构
                self._draw_robotic_bone(length, radius)
                
                # 坐标系推进到下一个关节
                glTranslatef(0.0, 0.0, length)
            
            # 3. 仿生圆润指尖
            self._draw_blunt_fingertip(radius, is_warn)

            glPopMatrix()

        def _draw_robotic_bone(self, length, radius):
            """绘制机器人骨骼：内层黑色连杆 + 外部白色装甲"""
            # 内层核心连杆 (深黑色碳纤维)
            glColor3f(0.15, 0.15, 0.15)
            gluCylinder(self.quadric, radius * 0.65, radius * 0.6, length, 12, 1)
            
            # 外层背部白色装甲片 (手背侧)
            glColor3f(0.85, 0.88, 0.90)
            glPushMatrix()
            glTranslatef(0, radius * 0.7, length / 2) # 移到连杆上方
            self._draw_box(radius * 1.8, radius * 0.6, length * 0.85)
            glPopMatrix()

        def _draw_servo_joint(self, radius, width, is_warn):
            """绘制高精度横向伺服电机 (替代圆球关节)"""
            glPushMatrix()
            glTranslatef(-width/2, 0, 0)
            glRotatef(90, 0, 1, 0) # 将圆柱体横置
            
            # 电机主体 (钛灰色)
            glColor3f(0.3, 0.35, 0.4)
            gluCylinder(self.quadric, radius, radius, width, 16, 1)
            
            # 两侧端盖
            glColor3f(0.2, 0.2, 0.2)
            gluDisk(self.quadric, 0, radius, 16, 1)
            glPushMatrix()
            glTranslatef(0, 0, width)
            gluDisk(self.quadric, 0, radius, 16, 1)
            glPopMatrix()
            
            # 电机状态指示灯 (光环)
            glDisable(GL_LIGHTING)
            if is_warn:
                glColor3f(1.0, 0.1, 0.2) # 警告红
            else:
                glColor3f(0.0, 0.9, 1.0) # 正常青
                
            glTranslatef(0, 0, width/2 - 0.5)
            gluCylinder(self.quadric, radius * 1.02, radius * 1.02, 1.0, 16, 1)
            glEnable(GL_LIGHTING)
            glPopMatrix()

        def _draw_blunt_fingertip(self, radius, is_warn):
            """绘制无尖峰的圆润机器人指尖"""
            glPushMatrix()
            # 黑色触控硅胶垫主体
            glColor3f(0.18, 0.2, 0.22)
            gluCylinder(self.quadric, radius * 0.8, radius * 0.8, 12, 16, 1)
            
            # 圆润的半球形封顶 (彻底去除尖峰)
            glTranslatef(0, 0, 12)
            gluSphere(self.quadric, radius * 0.8, 16, 16)
            
            # 指尖内嵌的微型状态指示灯
            glDisable(GL_LIGHTING)
            if is_warn:
                glColor3f(1.0, 0.1, 0.2)
            else:
                glColor3f(0.0, 0.9, 1.0)
            glTranslatef(0, radius * 0.5, 0) # 位于指甲盖位置
            gluSphere(self.quadric, radius * 0.3, 8, 8)
            glEnable(GL_LIGHTING)
            
            glPopMatrix()

        def _draw_box(self, w, h, d):
            """自定义长方体绘制函数 (长, 高, 深)"""
            w, h, d = w/2.0, h/2.0, d/2.0
            glBegin(GL_QUADS)
            glNormal3f(0, 0, 1)
            glVertex3f(-w, -h, d); glVertex3f(w, -h, d); glVertex3f(w, h, d); glVertex3f(-w, h, d)
            glNormal3f(0, 0, -1)
            glVertex3f(-w, -h, -d); glVertex3f(-w, h, -d); glVertex3f(w, h, -d); glVertex3f(w, -h, -d)
            glNormal3f(0, 1, 0)
            glVertex3f(-w, h, -d); glVertex3f(-w, h, d); glVertex3f(w, h, d); glVertex3f(w, h, -d)
            glNormal3f(0, -1, 0)
            glVertex3f(-w, -h, -d); glVertex3f(w, -h, -d); glVertex3f(w, -h, d); glVertex3f(-w, -h, d)
            glNormal3f(1, 0, 0)
            glVertex3f(w, -h, -d); glVertex3f(w, h, -d); glVertex3f(w, h, d); glVertex3f(w, -h, d)
            glNormal3f(-1, 0, 0)
            glVertex3f(-w, -h, -d); glVertex3f(-w, -h, d); glVertex3f(-w, h, d); glVertex3f(-w, h, -d)
            glEnd()

        def _draw_hologram_grid(self):
            """底部科技网格地基"""
            glDisable(GL_LIGHTING)
            glColor3f(0.0, 0.25, 0.35)
            glLineWidth(1.0)
            glBegin(GL_LINES)
            size, step, y_level = 200, 20, -50 # 地板在手掌下方
            for i in range(-size, size + 1, step):
                glVertex3f(i, y_level, -size)
                glVertex3f(i, y_level, size)
                glVertex3f(-size, y_level, i)
                glVertex3f(size, y_level, i)
            glEnd()
            glEnable(GL_LIGHTING)

        # ---------- 2D 数据浮层 ----------
        def _draw_hud(self, p):
            W, H = self.width(), self.height()
            
            p.setPen(QColor("#FFFFFF"))
            p.setFont(QFont("Consolas", 12, QFont.Bold))
            p.drawText(20, 30, "机械手模")
            
            p.setPen(QColor("#6E7681"))
            p.setFont(QFont("Consolas", 9))
            p.drawText(20, 50, "FULL CHASSIS & BLUNT SENSORS ACTIVE")

            pw, ph = 210, 170
            px, py = W - pw - 20, H - ph - 20
            p.fillRect(px, py, pw, ph, QColor(10, 12, 18, 200))
            p.setPen(QPen(QColor("#00E5FF"), 1))
            p.drawRect(px, py, pw, ph)
            
            names = ["大拇指(CH_0)", "食指 (CH_1)", "中指(CH_2)", "无名指  (CH_3)", "小指 (CH_4)"]
            for i in range(5):
                val = self._anim_data[i]
                y = py + 30 + i * 28
                
                p.setPen(QColor("#8C9CB2"))
                p.drawText(px + 15, y, names[i])
                
                c = QColor("#FF2A55") if val > 0.8 else QColor("#00E5FF")
                p.setPen(c)
                p.drawText(px + 105, y, f"{val:.3f}")
                
                bar_x = px + 150
                p.fillRect(bar_x, y - 8, 45, 6, QColor(25, 30, 40))
                p.fillRect(bar_x, y - 8, int(45 * val), 6, c)