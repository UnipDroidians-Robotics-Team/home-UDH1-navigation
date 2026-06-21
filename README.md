# home-UDH1-navigation

> [!IMPORTANT]
> Antes de clonar ou utilizar este repositório, leia obrigatoriamente o repositório [`home-UDH1-guide`](https://github.com/UnipDroidians-Robotics-Team/home-UDH1-guide.git).
>
> O guia contém a estrutura correta do workspace, a configuração do ambiente, as dependências e as instruções necessárias para trabalhar com a plataforma UDH1.
>
> **Não clone este repositório antes de concluir as instruções apresentadas no guia.**

## Descrição

Este repositório contém o pacote ROS 2 responsável pelos principais recursos de navegação da plataforma robótica UDH1.

O pacote reúne:

- comunicação serial com o Arduino;
- envio de comandos para o sistema de locomoção;
- leitura e publicação da odometria;
- publicação de transformações e estados das rodas;
- parada de segurança baseada no LIDAR;
- publicação da pose inicial;
- localização global;
- filtragem dos dados do laser;
- parâmetros do Navigation2;
- mapas utilizados na navegação e simulação.

Este é um repositório privado destinado ao uso interno da equipe UnipDroidians.

## Estrutura do repositório

```text
home-UDH1-navigation/
├── launch/
│   └── filter.launch.py
├── maps/
│   ├── udh1_map.pgm
│   ├── udh1_map.yaml
│   └── udh1_map.world
├── params/
│   ├── laser_filters.yaml
│   └── nav2_params.yaml
├── resource/
│   └── udh1_navigation
├── test/
├── udh1_navigation/
│   ├── __init__.py
│   ├── base_driver.py
│   ├── global_localization.py
│   ├── initial_pose_publisher.py
│   └── safe_stop.py
├── .gitignore
├── LICENSE
├── package.xml
├── setup.cfg
├── setup.py
└── README.md
```

O nome interno do pacote ROS 2 permanece:

```text
udh1_navigation
```

## Componentes principais

| Componente               | Função                                                                                              |
| ------------------------ | --------------------------------------------------------------------------------------------------- |
| `base_driver`            | Realiza a comunicação serial com o Arduino e publica odometria, estados das rodas e transformações. |
| `safe_stop`              | Interrompe o movimento quando um obstáculo é detectado na área de segurança.                        |
| `initial_pose_publisher` | Publica a pose inicial do robô para o sistema de localização.                                       |
| `global_localization`    | Solicita a localização global do robô pelo AMCL.                                                    |
| `filter.launch.py`       | Inicializa o filtro responsável por gerar o tópico `/scan_limpo`.                                   |
| `nav2_params.yaml`       | Contém os parâmetros utilizados pelo Navigation2.                                                   |
| `laser_filters.yaml`     | Contém as configurações do filtro do LIDAR.                                                         |

## Requisitos

O ambiente deve estar preparado conforme o `home-UDH1-guide`.

Principais requisitos:

- Ubuntu 22.04;
- ROS 2 Humble;
- Python 3.10;
- Navigation2;
- SLAM Toolbox;
- `laser_filters`;
- PySerial;
- demais pacotes do UDH1.

## Clonagem

> [!WARNING]
> Antes de executar o clone, confirme que todas as instruções do `home-UDH1-guide` foram concluídas.

```bash
cd ~/UnipDroidian/Home/UDH1/src
git clone https://github.com/UnipDroidians-Robotics-Team/home-UDH1-navigation.git
```

## Compilação

Na raiz do workspace:

```bash
cd ~/UnipDroidian/Home/UDH1
colcon build --packages-select udh1_navigation --symlink-install
source install/setup.bash
```

## Execução

A inicialização completa do sistema de navegação deve ser realizada pelo pacote `home-UDH1-bringup`:

```bash
ros2 launch udh1_bringup navigation.launch.py
```

Os componentes também podem ser executados separadamente para testes.

### Driver da base

```bash
ros2 run udh1_navigation base_driver
```

### Parada de segurança

```bash
ros2 run udh1_navigation safe_stop
```

### Pose inicial

```bash
ros2 run udh1_navigation initial_pose_publisher
```

### Localização global

```bash
ros2 run udh1_navigation global_localization
```

### Filtro do LIDAR

```bash
ros2 launch udh1_navigation filter.launch.py
```

## Comunicação com o firmware

O `base_driver` comunica-se com o Arduino utilizando atualmente:

```text
Porta: /dev/ttyACM0
Velocidade: 115200 baud
```

O nó recebe comandos pelo tópico:

```text
/cmd_vel_safe
```

E publica:

```text
/odom
/joint_states
```

A transformação entre `odom` e `base_footprint` também é publicada pelo nó.

## Observações

- O tópico filtrado do LIDAR é `/scan_limpo`.
- Os parâmetros físicos do robô e os limites de velocidade estão definidos no `base_driver.py`.
- Alterações em mapas, parâmetros do Nav2, odometria ou segurança devem ser testadas antes do merge.
- A porta serial pode variar conforme o computador utilizado.
- Os nomes dos tópicos e parâmetros podem ser revisados durante a padronização dos demais repositórios.

## Contribuição

As alterações devem seguir o fluxo de branches, commits e Pull Requests definido no `CONTRIBUTING.md` da organização.

Não faça alterações diretamente na branch `main`.

## Repositórios relacionados

- [`home-UDH1-guide`](https://github.com/UnipDroidians-Robotics-Team/home-UDH1-guide.git)
- [`home-UDH1-bringup`](https://github.com/UnipDroidians-Robotics-Team/home-UDH1-bringup.git)
- [`home-UDH1-firmware`](https://github.com/UnipDroidians-Robotics-Team/home-UDH1-firmware.git)
- [`home-UDH1-teleop`](https://github.com/UnipDroidians-Robotics-Team/home-UDH1-teleop.git)
- [`home-UDH1-description`](https://github.com/UnipDroidians-Robotics-Team/home-UDH1-description.git)
