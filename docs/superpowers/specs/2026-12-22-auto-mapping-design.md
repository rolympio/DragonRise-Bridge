# Detecção e mapeamento automáticos de controles USB

## Intenção
Instalar e conectar um controle USB bastam. O app detecta qualquer joystick/gamepad HID e o mapeia para um Xbox 360 virtual sem perguntar nada. Reduzir a interação humana é a diretriz principal. Remapear à mão existe só como ajuste opcional.

## Objetivos
- Aceitar qualquer joystick/gamepad HID, não só `0079:0006`.
- Mapear sozinho ao fim da instalação e a cada plugue (hot-plug).
- Escolher o perfil nesta ordem: ajuste do usuário (VID/PID) > perfil de fábrica verificado > dedução pelo descritor HID.
- Janela mostra "Controle detectado: X, mapeado automaticamente" e teste ao vivo.
- Botão **Ajustar** (opcional): aprender apertando; salva por VID/PID.

## Não objetivos
- Driver de kernel próprio (exige assinatura Microsoft/EV).
- Vários controles simultâneos (um por vez; lista para trocar).
- Banco de mapeamentos do SDL (índices diferentes do HID nativo; risco de erro silencioso).
- Contornar proteções de jogos.

## Anti-objetivos
- Qualquer etapa obrigatória de calibração ou configuração.
- Mapeamento errado silencioso sem forma de corrigir (por isso o teste ao vivo e o Ajustar).

## Restrições
- Windows 10/11 x64; ViGEmBus 1.22.0 (descontinuado); instalador sem Authenticode.
- Passos humanos inevitáveis: permissão de administrador do driver e aviso do SmartScreen.
- Base existente: `src/native_hid.py` (descritor HID), `src/bridge.py` (laço e Xbox virtual), `src/launcher.py` (Tk), `installer/DragonRise.iss`.

## Abordagens consideradas
- **A. Aprender apertando + perfis JSON por controle (escolhida, como camada opcional sobre o automático).**
- B. Só JSON à mão: inviável para leigos.
- C. Trocar a base pelo SDL: reescrita, reintroduz o mapa por índice abandonado.

## Desenho
1. `open_device` enumera todos os dispositivos HID de uso Joystick/Gamepad (Generic Desktop 4/5), sem VID/PID fixo. Vários: usa o escolhido; senão o primeiro.
2. Perfil = JSON `{vid,pid,botoes:{n:"A"..},eixos:{...},gatilhos:{...}}` em `%LOCALAPPDATA%\DragonRiseRoblox\perfis\`. Perfis de fábrica ficam no pacote (DragonRise: os três atuais).
3. Dedução (sem perfil): 1º par de eixos X/Y = analógico esquerdo; próximo par disponível (Z/Rz, depois Rx/Ry) = direito; eixo isolado com repouso numa ponta = gatilho; hat = direcional; botões 1..N na ordem padrão Xbox.
4. `make_report` passa a receber o perfil em vez de constantes fixas.
5. Janela: nome do controle, origem do perfil (ajuste/fábrica/deduzido), teste ao vivo, **Ajustar**.
6. Instalador: ao fim, lança o app com `--post-install`, que detecta o controle já conectado; sem controle, aguarda o plugue.

## Teste e verificação
- Testes unitários com descritores sintéticos (vários layouts) para a dedução e a precedência de perfis.
- CI existente (testes, build, self-test, instalador).
- Fora do alcance do CI: validação em controles físicos.

## A cargo do construtor
Formato exato do JSON, nomes de arquivos, texto da interface, detalhes do aprender-apertando.

## Riscos
A dedução é um palpite; controles fora do padrão podem sair trocados até o uso do Ajustar.
