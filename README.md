# DragonRise Bridge

**Transforme qualquer joystick/gamepad USB (testado de fábrica com o DragonRise 0079:0006) em um controle Xbox virtual para Windows, com detecção e mapeamento automáticos.**

**[⬇ Baixar o instalador (Windows 10/11 x64)](https://github.com/rolympio/DragonRise-Bridge/releases/latest/download/DragonRiseBridge-Setup-win64.exe)** · [Todas as versões](https://github.com/rolympio/DragonRise-Bridge/releases) · [Página do projeto](https://rolympio.github.io/DragonRise-Bridge/)

> Projeto independente, não afiliado à DragonRise, Microsoft ou Roblox. Versão experimental: testes simulados e de empacotamento não substituem a validação com o aparelho físico. O driver ViGEmBus é assinado, mas descontinuado; não há garantia de aceitação por todos os jogos. O aplicativo/instalador do projeto não tem certificado Authenticode contratado.

## Instalação (3 passos)

1. **Baixe** o instalador pelo link acima (ou em [Releases](https://github.com/rolympio/DragonRise-Bridge/releases/latest)) e execute. Se o SmartScreen avisar "editor desconhecido", clique em *Mais informações → Executar assim mesmo* (o instalador não tem assinatura paga).
2. **Aguarde.** O instalador não faz perguntas: copia o app, instala em silêncio o driver ViGEmBus 1.22.0 (já embutido no instalador, SHA-256 verificado no build, funciona offline) se ele ainda não existir, ativa o início com o Windows e abre o aplicativo. O único aviso será o pedido de administrador do próprio Windows para instalar o driver, que não dá para evitar.
3. **Conecte** o controle USB. Pronto: o aplicativo abre, detecta o controle, mapeia tudo sozinho e o Windows passa a ver um Xbox 360 virtual. Trocar de controle depois também é automático.

Para conferir, clique em **Teste do Windows** e mova os analógicos/botões. Depois abra um jogo ou experiência do Roblox com suporte a gamepad.

**Problemas?** O botão **Diagnóstico** abre o log. Se o controle não aparecer, desconecte e reconecte o USB; se algum botão estiver trocado, use **Ajustar botões (opcional)**: aperte o botão que deve ser cada função; o ajuste fica salvo para aquele modelo (**Restaurar automático** desfaz). Com vários controles conectados, escolha qual usar na lista. Abra uma [issue](https://github.com/rolympio/DragonRise-Bridge/issues) anexando o log.

Não é necessário instalar Python, editar arquivos ou calibrar botão por botão. A janela mostra os controles anunciados pelo descritor HID e o estado atual. Fechar a janela não encerra a ponte; use Pausar para parar. A inicialização automática é opcional e pode ser removida na própria janela.

O mapeamento é deduzido do descritor HID: primeiro par de eixos = analógico esquerdo, próximo par = direito, hat = direcional, botões na ordem padrão do Xbox. É um palpite educado: um modelo fora do padrão pode sair com botões trocados até usar o Ajuste. Um controle é usado por vez. O aplicativo nunca tenta contornar bloqueios de jogos, não injeta DLLs nos jogos e não desativa proteções do Windows.

## Arquitetura

- `src/profiles.py`: perfil do usuário > fábrica > dedução pelo descritor.
- `src/learn.py`: lógica do ajuste aperte-para-mapear.
- `src/native_hid.py`: HidD/HidP do Windows, HIDAPI, leitura por usage page em vez de um índice de eixo SDL.
- `src/bridge.py`: estado local, reconexão, dispositivo Xbox virtual via vgamepad.
- `src/launcher.py`: interface gráfica Tk, status, diagnóstico, ativação/pausa e início com Windows.
- `installer/DragonRise.iss`: instalador gráfico Inno Setup.
- `tests/`: testes determinísticos do parser e mapeamento (sem hardware real).

## Build reproduzível no Windows

O workflow **Windows installer** testa o código, empacota o executável de janela, faz smoke test de dependências, compila o assistente e gera o hash SHA-256. A primeira release é gerada somente depois que o job passa. Se uma versão já existir, ela não é sobrescrita.

Para compilar localmente com Python 3.12 e Inno Setup 6:

```powershell
$env:VGAMEPAD_SKIP_VIGEMBUS_INSTALL = 'true'
python -m pip install -r requirements-build.txt
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -v
python scripts/make_icon.py
python -m PyInstaller --noconfirm --clean --windowed --onedir --name DragonRise --icon installer/dragonrise.ico --collect-binaries vgamepad --collect-submodules vgamepad --paths src src/launcher.py
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" installer/DragonRise.iss
```

A saída fica em `out/`. O instalador não inclui dados pessoais, logs ou credenciais. Os relatórios de diagnóstico e estado momentâneo ficam localmente em `%LOCALAPPDATA%\DragonRiseRoblox`. Não há telemetria.

## Dependências e direitos

O código do projeto é licenciado sob a [GNU AGPL-3.0](LICENSE). Dependências mantêm as licenças originais: [HIDAPI](https://github.com/trezor/cython-hidapi), [vgamepad](https://github.com/yannbouteiller/vgamepad), [ViGEmBus](https://github.com/nefarius/ViGEmBus), [Python](https://docs.python.org/3/license.html), [PyInstaller](https://pyinstaller.org/en/stable/license.html) e [Inno Setup](https://jrsoftware.org/isinfo.php). O instalador do driver ViGEmBus (BSD-3-Clause) vem embutido sem alterações, com o hash do fornecedor verificado no build.
