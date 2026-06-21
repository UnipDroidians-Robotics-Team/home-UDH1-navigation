import rclpy
from rclpy.node import Node
from std_srvs.srv import Empty


class GlobalLocalization(Node):
    def __init__(self):
        super().__init__('global_localization')
        self.client = self.create_client(Empty, '/reinitialize_global_localization')

        self.get_logger().info('Aguardando o serviço do AMCL...')
        if not self.client.wait_for_service(timeout_sec=15.0):
            self.get_logger().error(
                'Serviço /reinitialize_global_localization indisponível. '
                'O AMCL está rodando?'
            )
            return

        self.call_service()

    def call_service(self):
        req = Empty.Request()
        future = self.client.call_async(req)
        future.add_done_callback(self.done)

    def done(self, future):
        try:
            future.result()
            self.get_logger().info(
                'Localização global iniciada! '
                'Mova o robô (teleop) para as partículas convergirem.'
            )
        except Exception as e:
            self.get_logger().error(f'Falha ao chamar o serviço: {e}')


def main():
    rclpy.init()
    node = GlobalLocalization()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()