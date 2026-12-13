# Hardware AI Assistant

A local-first Linux hardware Q&A assistant. Ask questions in plain English and let the application inspect the machine using fixed, read-only tools. With a Groq API key, an LLM chooses which inspection tool(s) to call and explains the verified results. Without a key, deterministic local inspection mode still works.

## Features

- Streamlit chat interface with conversation history and sample questions.
- Groq function/tool calling with a bounded orchestration loop.
- CPU, Linux-visible memory, storage, GPU, motherboard, and firmware RAM-slot inspection.
- Structured JSON results with source labels and explicit uncertainty.
- Strict tool allow-list: no shell input from the user or model, no `shell=True`, no command arguments supplied by the model, and command timeouts.
- Read-only inspections only. The application never installs packages, changes settings, writes to hardware, or invokes `sudo`.
- Local-only fallback when no Groq key is provided.
- WSL detection and warnings for virtualized or unavailable hardware information.
- Unit tests for the allow-list and dispatcher safeguards.

## Architecture

```text
Streamlit UI (app.py)
       |
       +---- Local mode (no API key) ------> Python inspectors
       |
       +---- Groq tool-calling agent ------> Fixed tool schemas
                                              |
                                      Safe dispatcher
                                              |
                                 Allow-listed read-only tools
                         (lscpu / psutil / lsblk / lspci / dmidecode)
```

The model does not execute commands. It can request only one of the named functions in `ai/agent.py`. `dispatch_tool()` validates the function name and rejects all arguments. `run_allowed_command()` maps fixed command keys to hard-coded argument tuples and calls `subprocess.run()` with `shell=False` and a timeout.

## Requirements

- Linux (Ubuntu recommended) or a Linux VM. WSL2 can be used for development and demonstration.
- Python 3.10 or newer.
- `lscpu`, `lsblk`, and `lspci` for the corresponding inspection features. `dmidecode` is optional for firmware data and often needs elevated permissions; it is not expected to expose physical firmware details inside WSL2.
- A Groq API key for AI tool-calling mode. Without it, local-only mode is available.

## Setup on Ubuntu / WSL2

Open Ubuntu and run:

```bash
cd ~
mkdir -p hardware-ai-assistant
```

Copy this project folder into `~/hardware-ai-assistant` (or clone your GitHub repository), then:

```bash
cd ~/hardware-ai-assistant
sudo apt update
sudo apt install -y python3 python3-venv python3-pip pciutils dmidecode
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Configure Groq (optional but recommended for demonstrating tool calling)

Create a `.env` file:

```bash
cp .env.example .env
nano .env
```

Replace `your_groq_api_key_here` with your Groq key. Do not share the key or commit `.env` to GitHub. You can also enter the key in the app sidebar for the current session.

### Run

```bash
streamlit run app.py
```

Streamlit will print a local URL, normally `http://localhost:8501`. Open it in your browser.

## Example questions

- Give me an overview of my laptop hardware.
- How many CPU cores and threads do I have?
- How much RAM is visible to Linux?
- Is my disk NVMe or SATA?
- What GPU can Linux detect?
- Can I upgrade my RAM, and how much?
- What motherboard model is detected?
- What information is unavailable and why?

## Safety design

1. **No arbitrary shell execution:** model tool calls contain a tool name and JSON arguments, but every current tool accepts no arguments. Unknown tools and non-empty arguments are rejected.
2. **Allow-listed commands only:** commands and all flags are constants in `tools/command_runner.py`.
3. **No shell:** subprocess uses an argument list and `shell=False`.
4. **Timeouts and output limits:** each command has a timeout; captured output is capped before it is returned to the model/UI.
5. **Read-only scope:** the tools query system state only. `dmidecode` is never run through `sudo`; if permission is unavailable, the app reports that fact.
6. **Bounded agent loop:** at most five tool-calling rounds are permitted.
7. **No secrets in source:** `.env` is excluded by `.gitignore`.

## Accuracy and limitations

- The app reports what the current Linux environment can actually see. It does not infer a specification from a laptop brand or CPU family.
- WSL2 is a virtualized Linux environment. CPU details may be exposed, but memory figures can reflect WSL limits, disks may appear as virtual disks, and motherboard/physical RAM slot/GPU details may be missing. The application labels these limitations instead of presenting them as confirmed physical-laptop specifications.
- `dmidecode` can require root permissions and firmware/SMBIOS access. This application does not request a password or elevate itself. Missing slot counts or maximum RAM capacity remain unknown.
- A rotational flag or transport field may be blank or virtualized. The assistant must not label a disk NVMe unless the reported evidence supports it.
- GPU detection depends on `lspci`, `nvidia-smi`, drivers, and virtualization support. Failure to identify a GPU does not mean no GPU exists.

## Privacy

- **Local-only mode:** when no Groq key is supplied, hardware inspection and response formatting run locally; no prompts or hardware results are sent to an LLM provider.
- **Groq mode:** the user's question, recent chat text, and selected hardware-tool results are sent to Groq to generate the answer. Do not use this mode if that data must remain entirely on the machine. Review Groq's current privacy and data-retention terms before using it with sensitive systems.
- The project does not intentionally collect serial numbers. The motherboard inspector omits the board serial number.

## Run tests

From the project root with the virtual environment activated:

```bash
python -m unittest discover -s tests -v
```

## Suggested demo flow

1. Start the app and ask for a hardware overview.
2. Ask a follow-up such as "How many logical processors does it have?".
3. Ask "Can I add more RAM?" and show how the app reports unavailable firmware/slot details rather than guessing.
4. Open the "Hardware tools used / raw evidence" expander to show the source data that supports the answer.
5. Explain the safe tool-calling loop: model request -> local allow-listed dispatcher -> read-only inspection -> structured result -> model explanation.

## Project layout

```text
hardware-ai-assistant/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── ai/
│   ├── __init__.py
│   ├── agent.py
│   ├── local_mode.py
│   └── prompts.py
├── tools/
│   ├── __init__.py
│   ├── command_runner.py
│   └── inspectors.py
└── tests/
    └── test_safety.py
```


## Official references

- Groq tool use overview: https://console.groq.com/docs/tool-use/overview
- Groq local tool calling: https://console.groq.com/docs/tool-use/local-tool-calling
- Groq API quickstart and model example: https://console.groq.com/docs/quickstart
