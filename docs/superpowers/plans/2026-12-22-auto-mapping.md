# Mapeamento automático de controles USB — Plano de implementação

> **Para agentes:** SUB-SKILL OBRIGATÓRIA: superpowers:subagent-driven-development ou superpowers:executing-plans. Passos usam checkbox (`- [ ]`).

**Goal:** Detectar qualquer joystick/gamepad HID e mapeá-lo sozinho para um Xbox 360 virtual, com ajuste opcional por aprender-apertando.

**Architecture:** Novo módulo puro `profiles.py` decide o perfil (ajuste do usuário > fábrica > dedução pelo descritor). `native_hid.make_report`/`InputState` passam a ser guiados por esse perfil. `open_device` deixa de fixar VID/PID. A janela mostra o controle detectado e oferece **Ajustar**.

**Tech Stack:** Python 3.12, ctypes/HID nativo, hidapi, vgamepad, Tk, unittest, Inno Setup, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-22-auto-mapping-design.md`

## Global Constraints
- Windows 10/11 x64; ViGEmBus 1.22.0; sem Authenticode; licença AGPL-3.0.
- Nenhuma etapa obrigatória de configuração; um controle por vez.
- Sem banco do SDL. Textos de interface em português do Brasil.
- Rodar testes: `PYTHONPATH=src /c/Users/rolym/AppData/Local/Programs/Python/Python312/python.exe -m unittest discover -s tests` (os 11 testes atuais devem continuar passando).
- Perfis do usuário em `%LOCALAPPDATA%\DragonRiseRoblox\perfis\<vid>_<pid>.json` (4 dígitos hex minúsculos).

## Review Focus
- JSON de perfil corrompido ou com chaves inválidas → ignora e cai para fábrica/dedução, sem travar. (Task 1)
- Controle sem hat e sem botões 13–16, ou só com um analógico → sem erro, comandos ausentes ficam neutros. (Task 1)
- Faixa 0..65535 ou com sinal nos eixos do gatilho → valor 0..1 correto. (Task 2)
- Dois controles conectados → usa o primeiro (ou o escolhido), sem exceção. (Task 3)
- Regressão do DragonRise `0079:0006`: mesmo mapa de antes. (Tasks 1–2)

---

### Task 1: Módulo de perfis

**Files:** Create `src/profiles.py`, `tests/test_profiles.py`

**Interfaces:**
- Produces:
  - `Profile = dict` com chaves `name:str, origin:str('usuario'|'fabrica'|'deduzido'), buttons:dict[int,str], left:(int,int), right:(int,int)|None, lt:tuple|None, rt:tuple|None`; `lt`/`rt` são `('button',n)` ou `('axis',usage)`.
  - `deduce(axes: set[int], button_ids: set[int]) -> Profile`
  - `factory(vid:int, pid:int, preset:str='padrao') -> Profile | None` (só `0x0079,0x0006`, usando `native_hid.PRESETS`)
  - `load_profile(vid, pid, axes, button_ids, preset='padrao', root=None) -> Profile`
  - `save_profile(vid, pid, profile, root=None) -> None`

- [ ] **Step 1: Testes que falham** em `tests/test_profiles.py`:
  - `test_deduce_dragonrise_like`: `deduce({0x30,0x31,0x32,0x35,0x39}, set(range(1,13)))` → `left==(0x30,0x31)`, `right==(0x32,0x35)`, `lt==('button',7)`, `rt==('button',8)`, `buttons[1]=='A'`, `origin=='deduzido'`.
  - `test_deduce_xinput_like`: eixos `{0x30,0x31,0x33,0x34,0x32}` → `right==(0x33,0x34)`, `lt==('axis',0x32)`, `rt is None`, `buttons[7]=='BACK'`, `buttons[8]=='START'`.
  - `test_deduce_single_stick`: `deduce({0x30,0x31}, {1,2})` → `right is None`, `lt is None`.
  - `test_precedence`: com `root` temporário, sem arquivo → `factory` para `0x0079,0x0006` (`origin=='fabrica'`); após `save_profile` → `origin=='usuario'`; VID/PID desconhecido → `'deduzido'`.
  - `test_corrupt_json`: arquivo com `{not json` e outro com `{"buttons": 5}` → `load_profile` devolve o de fábrica/dedução, sem exceção.
- [ ] **Step 2:** Rodar e ver falhar (`ModuleNotFoundError: profiles`).
- [ ] **Step 3:** Implementar `profiles.py`. Regras de `deduce`: direito = `(0x32,0x35)` se ambos, senão `(0x33,0x34)` se ambos, senão `None`; eixos em `{0x32..0x35}` não usados viram `lt` e depois `rt` como `('axis',u)` (ordenados); sem sobra, `lt/rt = ('button',7/8)` se esses botões existem. Tabela de botões: com gatilhos em botões `{1:A,2:B,3:X,4:Y,5:LB,6:RB,9:BACK,10:START,11:L3,12:R3}`; com gatilhos em eixo `{1:A,2:B,3:X,4:Y,5:LB,6:RB,7:BACK,8:START,9:L3,10:R3}`; só ids presentes. `load_profile` valida o JSON (tipos, nomes de botão em `bridge.BUTTONS`, chaves int) e descarta o inválido. `# shortcut: gatilho em eixo assume um eixo por gatilho; Z combinado do XInput-DInput não é separado, melhorar se aparecer controle assim`.
- [ ] **Step 4:** Rodar os testes; todos passam.
- [ ] **Step 5:** `git add src/profiles.py tests/test_profiles.py && git commit -m "profiles: dedução e precedência de perfis"`

### Task 2: Relatório guiado pelo perfil

**Files:** Modify `src/native_hid.py` (`make_report`, `InputState`); Test `tests/test_native.py`

**Interfaces:**
- Consumes: `profiles.Profile`.
- Produces: `make_report(values, buttons, hat, preset='padrao', present=(), button_ids=(), profile=None)` — com `profile=None` mantém o comportamento atual; `InputState(descriptor, preset='padrao', profile=None)`; `InputState.update` devolve a mesma tupla `(lx,ly,rx,ry,lt,rt,buttons)`.

- [ ] **Step 1: Testes que falham** em `tests/test_native.py`:
  - `test_profile_axis_trigger`: perfil com `lt==('axis',0x32)`, eixo 0..255, `InputState.update({0x32:255},{})[4]==1.0` e `update({0x32:0},{})[4]==0.0` (normalização 0..1 sem zona morta central).
  - `test_profile_remap`: perfil com `buttons={1:'B'}` → botão 1 vira `('B',)`.
  - `test_profile_none_is_legacy`: os testes existentes continuam passando sem alteração.
- [ ] **Step 2:** Rodar e ver falhar.
- [ ] **Step 3:** Implementar: com `profile`, `left/right` escolhem os usos dos eixos, `buttons` o mapa, `lt/rt` botão (1.0/0.0) ou eixo `(raw-lo)/(hi-lo)` limitado a 0..1; sem `profile`, caminho atual intacto.
- [ ] **Step 4:** Rodar toda a suíte; passa.
- [ ] **Step 5:** `git add src/native_hid.py tests/test_native.py && git commit -m "native_hid: relatório guiado por perfil"`

### Task 3: Detecção genérica e ponte

**Files:** Modify `src/native_hid.py` (`open_device`), `src/bridge.py` (`run`, `status`); Test `tests/test_native.py`

**Interfaces:**
- Produces: `open_device(prefer_path=None) -> (dev, desc, path, info) | None` onde `info={'vid':int,'pid':int,'name':str}`; `native_hid.list_devices() -> list[dict]` (`path,vid,pid,name`) dos HID Generic Desktop uso 4/5.
- Status JSON ganha `controle: {name, vid, pid, origem}`, `controles: [{path,name}]`, `raw: {botoes:[int], eixos:{usage:int}}`.

- [ ] **Step 1: Teste que falha**: `test_pick_first_of_many` — com `hid.enumerate` simulado devolvendo dois dispositivos, `native_hid.choose(devs, prefer_path=None)` devolve o primeiro e `choose(devs,'b')` o segundo; lista vazia → `None`.
- [ ] **Step 2:** Rodar e ver falhar.
- [ ] **Step 3:** Implementar `choose`, `list_devices`, generalizar `open_device` (sem VID/PID, sem o erro de "mais de uma coleção"; descartar coleções sem X/Y como já faz) e, em `bridge.run`, usar `profiles.load_profile` com `InputState(desc, preset(), profile)`, checar presença do `path` com `hid.enumerate()` sem filtro, publicar os campos novos no status. Escolha do usuário lida de `%LOCALAPPDATA%\DragonRiseRoblox\controle.txt` (path), trocar reinicia a ponte como o perfil faz hoje.
- [ ] **Step 4:** Rodar a suíte; passa.
- [ ] **Step 5:** `git add src tests && git commit -m "bridge: detecção genérica de controles HID"`

### Task 4: Janela — detectado, lista e Ajustar

**Files:** Modify `src/launcher.py`; Create `src/learn.py`; Test `tests/test_learn.py`

**Interfaces:**
- Consumes: campos novos do status (Task 3), `profiles.save_profile`.
- Produces: `learn.next_press(prev:set[int], now:set[int]) -> int | None` (primeiro botão novo, ou `None`); `learn.apply(profile, xbox_button:str, hw_button:int) -> Profile` (remove o uso anterior de `hw_button`, grava o novo; `LT`/`RT` viram `('button',n)`).

- [ ] **Step 1: Testes que falham**: `next_press({1},{1,3})==3`, `next_press({1},{1})is None`, `apply` troca o botão e não deixa duas funções no mesmo botão físico.
- [ ] **Step 2:** Rodar e ver falhar.
- [ ] **Step 3:** Implementar `learn.py`; na janela: linha "Controle detectado: <nome> — mapeado automaticamente (<origem>)", combo de controles quando houver mais de um, botão **Ajustar** que percorre A,B,X,Y,LB,RB,BACK,START,L3,R3,LT,RT mostrando "Aperte o botão que deve ser X" (usa `status.raw.botoes`), com **Pular** e **Cancelar**, e salva com `save_profile` ao concluir; botão **Restaurar automático** apaga o arquivo do usuário. Remover o combo antigo de 3 perfis (os perfis de fábrica seguem sendo escolhidos por `preset()`).
- [ ] **Step 4:** Rodar a suíte e abrir a janela com `PYTHONPATH=src python src/launcher.py --self-test` (exit 0).
- [ ] **Step 5:** `git add src tests && git commit -m "launcher: controle detectado e Ajustar"`

### Task 5: Versão 0.5.0, documentação e release

**Files:** Modify `src/launcher.py` (`VERSION`), `installer/DragonRise.iss` (`MyAppVersion`), `.github/workflows/windows-release.yml` (tag, título, notas), `README.md`, `docs/index.html`

- [ ] **Step 1:** Trocar `0.4.0` por `0.5.0` nos quatro lugares; README e página: "funciona com qualquer controle USB HID; mapeamento automático; **Ajustar** é opcional", e remover a menção de `0079:0006` como único suportado (manter como modelo testado de fábrica).
- [ ] **Step 2:** Suíte completa passa; `git push`.
- [ ] **Step 3:** `gh workflow run "Windows installer" --ref main`, esperar com `gh run watch --exit-status`; sucesso.
- [ ] **Step 4:** `gh release view v0.5.0 --json assets` lista `DragonRiseBridge-Setup-win64.exe` e `SHA256SUMS.txt`; o link `releases/latest/download/...` responde 200.
- [ ] **Step 5:** Commit final do que sobrar.

## Autorrevisão
- Cobertura do spec: detecção genérica (T3), precedência e dedução (T1), hot-plug e um controle por vez (T3), janela e Ajustar (T4), instalador usa `--post-install` já existente, que passa a detectar qualquer controle (sem mudança no `.iss` além da versão, T5).
- Fora deste plano: aprender eixos/direcional (o Ajustar cobre só botões e gatilhos em botão); validação em controle físico.
