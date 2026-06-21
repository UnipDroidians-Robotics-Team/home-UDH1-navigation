#!/usr/bin/env python3

import math
import serial

import rclpy
from rclpy.node import Node

from geometry_msgs.msg import Twist, TransformStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import JointState
import tf2_ros


class BaseDriver(Node):
    def __init__(self):
        super().__init__('base_driver')

        # =========================
        # PARÂMETROS DO ROBÔ
        # =========================
        self.wheel_base = 0.250
        self.wheel_diameter = 0.155
        self.wheel_radius = self.wheel_diameter / 2.0
        self.pulses_per_rev = 60.0  # tem que ser o mesmo do Arduino (quadratura x4)
        self.meters_per_pulse = (
            3.14159 * self.wheel_diameter
        ) / self.pulses_per_rev

        # Limites de entrada (mesmos do teleop)
        self.max_linear = 0.5
        self.max_angular = 1.0

        # =========================
        # SERIAL
        # =========================
        self.serial_port = '/dev/ttyACM0'
        self.baud_rate = 115200
        self.serial_buffer = ""

        try:
            self.ser = serial.Serial(
                self.serial_port,
                self.baud_rate,
                timeout=0
            )
            self.get_logger().info(
                f'Conectado em {self.serial_port}'
            )
        except Exception as e:
            self.get_logger().error(
                f'Erro serial: {e}'
            )
            self.ser = None

        # =========================
        # ESTADO ODOM
        # =========================
        self.x = 0.0
        self.y = 0.0
        self.th = 0.0

        self.last_left_pulses = None
        self.last_right_pulses = None

        # =========================
        # ROS
        # =========================
        # IMPORTANTE: assina /cmd_vel_safe (saída do safe_stop),
        # NÃO o /cmd_vel cru. Assim o freio de segurança fica no caminho:
        #   teleop -> /cmd_vel -> safe_stop -> /cmd_vel_safe -> base_driver
        self.cmd_sub = self.create_subscription(
            Twist,
            '/cmd_vel_safe',
            self.cmd_callback,
            10
        )

        self.odom_pub = self.create_publisher(
            Odometry,
            'odom',
            10
        )

        self.joint_pub = self.create_publisher(
            JointState,
            'joint_states',
            10
        )

        self.tf_broadcaster = tf2_ros.TransformBroadcaster(self)

        self.timer = self.create_timer(
            0.02,
            self.read_serial
        )

    # =====================================
    # CMD_VEL -> Arduino
    #
    # >>> MAPEAMENTO PARA TELEOP (mixer arcade) <<<
    # Produz comando NORMALIZADO por roda em [-1, 1].
    # Bom pra dirigir no teclado, mas NÃO é m/s calibrado.
    # Quando for usar o Nav2, troque este bloco por um mapa
    # velocidade(m/s) -> PWM calibrado.
    # =====================================
    def cmd_callback(self, msg):

        # normaliza linear e angular separadamente -> autoridade boa nos dois
        lin = max(-1.0, min(1.0, msg.linear.x / self.max_linear))
        ang = max(-1.0, min(1.0, msg.angular.z / self.max_angular))

        # mixagem tank/arcade
        cmd_left = max(-1.0, min(1.0, lin - ang))
        cmd_right = max(-1.0, min(1.0, lin + ang))

        # ESQUERDA primeiro, DIREITA depois (igual ao firmware)
        cmd = f"CMD:{cmd_left:.3f};{cmd_right:.3f}\n"

        if self.ser and self.ser.is_open:
            try:
                self.ser.write(cmd.encode())
            except Exception as e:
                self.get_logger().warn(
                    f'Erro enviando serial: {e}'
                )

    # =====================================
    # QUATERNION
    # =====================================
    def yaw_to_quaternion(self, yaw):
        qz = math.sin(yaw / 2.0)
        qw = math.cos(yaw / 2.0)
        return qz, qw

    # =====================================
    # SERIAL -> ODOM  (inalterado)
    # =====================================
    def read_serial(self):

        if self.ser is None:
            return

        try:
            n = self.ser.in_waiting

            if n <= 0:
                return

            data = self.ser.read(
                n
            ).decode(
                'utf-8',
                errors='ignore'
            )

            self.serial_buffer += data

            if '\n' not in self.serial_buffer:
                return

            lines = self.serial_buffer.split('\n')
            self.serial_buffer = lines[-1]

            valid_line = None

            for line in lines[:-1]:
                line = line.strip()

                if line.startswith("ODO:"):
                    valid_line = line

            if valid_line is None:
                return

            payload = valid_line.replace(
                "ODO:",
                ""
            ).split(";")

            if len(payload) != 3:
                return

            left_p = int(payload[0])
            right_p = int(payload[1])
            dt_ms = int(payload[2])

            if dt_ms <= 0:
                return

            dt = dt_ms / 1000.0

            # primeira leitura
            if self.last_left_pulses is None:
                self.last_left_pulses = left_p
                self.last_right_pulses = right_p
                return

            # ==========================
            # DELTAS
            # ==========================
            d_left = (
                left_p - self.last_left_pulses
            )

            d_right = (
                right_p - self.last_right_pulses
            )

            self.last_left_pulses = left_p
            self.last_right_pulses = right_p

            # ATENÇÃO: o firmware já inverte o sinal da roda direita
            # (pulsosDir-- no sentido pra frente). Esta linha inverte
            # DE NOVO. Se a odometria andar pro lado errado em curva,
            # COMENTE esta linha. (Mantido como estava no teu arquivo.)
            d_right = -d_right

            dist_left = (
                d_left *
                self.meters_per_pulse
            )

            dist_right = (
                d_right *
                self.meters_per_pulse
            )

            v_left = dist_left / dt
            v_right = dist_right / dt

            # ==========================
            # ODOM PADRÃO
            # ==========================
            v = (
                v_right + v_left
            ) / 2.0

            w = (
                v_right - v_left
            ) / self.wheel_base

            self.x += (
                v *
                math.cos(self.th) *
                dt
            )

            self.y += (
                v *
                math.sin(self.th) *
                dt
            )

            self.th += w * dt

            now = self.get_clock().now()

            # ==========================
            # ODOM MSG
            # ==========================
            odom = Odometry()

            odom.header.stamp = now.to_msg()
            odom.header.frame_id = "odom"
            odom.child_frame_id = "base_footprint"

            odom.pose.pose.position.x = self.x
            odom.pose.pose.position.y = self.y

            qz, qw = self.yaw_to_quaternion(
                self.th
            )

            odom.pose.pose.orientation.z = qz
            odom.pose.pose.orientation.w = qw

            odom.twist.twist.linear.x = v
            odom.twist.twist.angular.z = w

            self.odom_pub.publish(odom)

            # ==========================
            # TF
            # ==========================
            tf = TransformStamped()

            tf.header.stamp = now.to_msg()
            tf.header.frame_id = "odom"
            tf.child_frame_id = "base_footprint"

            tf.transform.translation.x = self.x
            tf.transform.translation.y = self.y

            tf.transform.rotation.z = qz
            tf.transform.rotation.w = qw

            self.tf_broadcaster.sendTransform(tf)

            # ==========================
            # JOINT STATES
            # ==========================
            js = JointState()

            js.header.stamp = now.to_msg()

            js.name = [
                'left_wheel_joint',
                'right_wheel_joint'
            ]

            js.position = [
                left_p * self.meters_per_pulse
                / self.wheel_radius,

                right_p * self.meters_per_pulse
                / self.wheel_radius
            ]

            js.velocity = [
                v_left / self.wheel_radius,
                v_right / self.wheel_radius
            ]

            self.joint_pub.publish(js)

        except Exception as e:
            self.get_logger().warn(
                f'Erro serial: {e}'
            )


def main(args=None):
    rclpy.init(args=args)
    node = BaseDriver()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()