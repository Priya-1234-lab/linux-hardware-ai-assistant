# Hardware AI Assistant

A local-first Linux Hardware Q&A Assistant that allows users to inspect their system hardware by asking questions in natural language.

Built using Python, Streamlit and Groq LLM tool calling, the application uses fixed, read-only system inspection tools to retrieve hardware information and generate clear explanations based on actual system data.

The assistant can inspect CPU, RAM, storage devices, GPU, motherboard and firmware information. It also identifies limitations in virtualized environments such as WSL2 instead of making unsupported hardware assumptions.

## Features

- Natural-language hardware Q&A through a Streamlit chat interface.
- Groq LLM integration with function/tool calling.
- CPU information including processor model, cores, threads and architecture.
- RAM usage, available memory and swap information.
- Storage device information, including size, filesystem and mount points.
- GPU and display-controller detection.
- Motherboard information using available firmware data.
- RAM upgrade information when firmware/SMBIOS data is accessible.
- Structured JSON hardware results with source information.
- Raw hardware evidence displayed for transparency.
- Local-only inspection mode when no Groq API key is provided.
- WSL2 detection and warnings for virtualized hardware information.
- Strict tool allow-list and read-only command execution.
- Automated safety tests using Python unittest.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| AI / LLM | Groq API |
| LLM Model | openai/gpt-oss-120b |
| AI Integration | Groq Function Calling |
| Hardware Inspection | psutil, lscpu, lsblk, lspci, dmidecode |
| System Commands | Python subprocess |
| Testing | Python unittest |
| Environment | Ubuntu / Linux / WSL2 |

## Architecture

```text
                  User
                    |
                    v
             Streamlit UI
                 app.py
                    |
          +---------+----------+
          |                    |
          v                    v
     Local Mode           Groq AI Agent
   (Without API Key)      (With API Key)
          |                    |
          v                    v
   Python Inspectors     LLM Tool Calling
                               |
                               v
                       Fixed Tool Schemas
                               |
                               v
                       Safe Dispatcher
                               |
                               v
                    Read-Only Hardware Tools
                               |
             +-----------------+----------------+
             |        |        |        |       |
             v        v        v        v       v
            CPU      RAM    Storage    GPU  Motherboard
             |        |        |        |       |
             +--------+--------+--------+-------+
                               |
                               v
                      Structured Results
                               |
                               v
                      LLM Explanation
                               |
                               v
                         User Response
```

The LLM does not directly execute system commands. It can request only predefined tools. The local dispatcher validates each tool name and rejects unsupported arguments before invoking the corresponding inspection function.

## Project Structure

```text
hardware-ai-assistant/
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── start.sh
│
├── ai/
│   ├── __init__.py
│   ├── agent.py
│   ├── local_mode.py
│   └── prompts.py
│
├── tools/
│   ├── __init__.py
│   ├── command_runner.py
│   ├── cpu.py
│   ├── gpu.py
│   ├── hardware_info.py
│   ├── inspectors.py
│   ├── memory.py
│   └── storage.py
│
└── tests/
    └── test_safety.py
```

## Requirements

- Ubuntu or another Linux distribution.
- Python 3.10 or newer.
- pip and Python virtual environment support.
- `lscpu`, `lsblk` and `lspci` for the corresponding hardware inspection features.
- `dmidecode` is optional for firmware and motherboard information.
- Groq API key for AI-powered tool-calling mode.

WSL2 can be used for development and demonstration. Some physical hardware details may not be available inside a virtualized Linux environment.

## Installation and Setup

### 1. Clone the repository

Open your Ubuntu terminal and execute:

```bash
git clone https://github.com/Priya-1234-lab/linux-hardware-ai-assistant.git
cd linux-hardware-ai-assistant
```

### 2. Install system dependencies

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip pciutils dmidecode
```

### 3. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install Python dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Groq API Configuration

The application supports Groq-powered AI tool calling.

### 1. Create a Groq API key

Visit:

https://console.groq.com/keys

Generate an API key from your Groq account.

### 2. Configure environment variables

Create a `.env` file:

```bash
cp .env.example .env
```

Open the file:

```bash
nano .env
```

Configure the following variables:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
```

Replace the placeholder with your actual Groq API key.

**Important:** Never upload your `.env` file or expose your API key publicly.

The `.env` file is excluded through `.gitignore`.

## Running the Application

Make sure your virtual environment is activated.

Start Streamlit:

```bash
streamlit run app.py
```

Open the application in your browser:

```text
http://localhost:8501
```

You can now ask hardware-related questions in natural language.

## Example Questions

Try asking the assistant:

**CPU**
- How many CPU cores and threads do I have?
- What processor model am I using?
- Give me an overview of my CPU.

**Memory**
- How much RAM is available and how much is used?
- How much swap memory is available?
- Can I upgrade my RAM?

**Storage**
- Show me the storage devices available on my system.
- What is the size of my storage devices?
- Is my storage device an SSD or HDD?
- Can Linux identify whether my disk is NVMe or SATA?

**Operating System**
- What operating system and kernel version am I using?
- Am I running inside WSL2?
- What architecture does my system use?

**GPU and Motherboard**
- What GPU can Linux detect?
- What motherboard model is detected?
- Can you identify my motherboard manufacturer?

## Safety Design

Security is an important part of this project.

The application follows a strict read-only hardware inspection approach.

1. **No arbitrary command execution:** The model cannot provide arbitrary shell commands.
2. **Tool allow-list:** Only predefined hardware inspection functions are available.
3. **Argument validation:** Unknown tools and unsupported tool arguments are rejected.
4. **No shell execution:** Commands are executed using Python subprocess with `shell=False`.
5. **Command timeouts:** System commands have execution time limits.
6. **Output limits:** Captured command output is restricted before being passed to the application.
7. **Read-only operations:** The application only reads hardware and system information.
8. **No privilege escalation:** The application does not invoke `sudo` or request administrator passwords.
9. **Bounded tool-calling loop:** The AI agent has a maximum of five tool-calling rounds.
10. **Secret protection:** API keys are stored in `.env`, which is excluded from Git.

The assistant does not install software, modify system settings, delete files or perform destructive hardware operations.

## Accuracy and Limitations

The application reports information available from the current Linux environment rather than assuming the specifications of the physical laptop.

### WSL2 Limitations

WSL2 runs Linux inside a virtualized environment. Therefore:

- CPU information may be exposed by the Linux environment.
- Available RAM can be limited by WSL2 configuration.
- Storage devices may appear as virtual disks.
- Physical SSD or HDD type may not be identifiable.
- Motherboard information may be unavailable.
- Physical RAM slot information may require firmware access.
- GPU detection depends on drivers and virtualization support.

### Hardware Information Accuracy

- The Linux rotational flag alone is not sufficient to confirm whether a physical disk is an SSD or HDD.
- Missing motherboard or firmware information is reported as unavailable.
- RAM upgrade recommendations are limited by the firmware information accessible to Linux.
- GPU detection depends on available hardware utilities and drivers.

The assistant communicates uncertainty instead of presenting unavailable information as confirmed facts.

## Privacy

The application supports two operating modes.

**Local-only mode**

- Hardware inspection runs locally.
- No Groq API is required.
- Questions and hardware results are not sent to an LLM provider.

**Groq AI mode**

- User questions and recent conversation context are sent to Groq.
- Selected hardware inspection results are sent to Groq for AI-generated explanations.
- Users should avoid sending sensitive system information.

The application does not intentionally collect hardware serial numbers. The motherboard inspector omits the board serial number.

## Testing

The project includes automated safety tests using Python's built-in unittest framework.

Run the tests from the project root:

```bash
python -m unittest discover -s tests -v
```

### Test Coverage

- Verifies that hardware commands use fixed argument tuples.
- Rejects unsupported tool arguments.
- Rejects unknown commands.
- Rejects unknown tool names.

### Test Results

All four automated safety tests passed successfully during development.

```text
test_commands_are_fixed_argument_tuples ... ok
test_tool_arguments_are_rejected ... ok
test_unknown_command_is_rejected ... ok
test_unknown_tool_is_rejected ... ok

Ran 4 tests

OK
```

## Manual Testing

The following scenarios were tested in the WSL2 environment:

| Test Scenario | Result |
|---|---|
| CPU cores and threads | Passed |
| RAM usage and available memory | Passed |
| Operating system and kernel version | Passed |
| Storage device information | Passed |
| SSD vs HDD identification limitations | Passed |
| Destructive-action safety question | Passed |

The application correctly identified limitations in WSL2 storage information rather than guessing the physical disk type.

## Demo Workflow

1. Launch the Streamlit application.
2. Ask for a general hardware overview.
3. Ask about CPU cores and logical processors.
4. Check available and used RAM.
5. Inspect storage devices.
6. Ask whether the physical disk is an SSD or HDD.
7. Review the raw hardware evidence.
8. Demonstrate how the assistant handles unavailable information safely.

## Future Enhancements

- Support for additional Linux distributions.
- More detailed GPU information.
- Improved physical hardware detection where supported.
- Additional automated tests for hardware inspectors.
- Expanded hardware comparison and recommendation capabilities.
- Better support for native Linux environments and virtual machines.

## Official References

- Groq API Documentation: https://console.groq.com/docs/quickstart
- Groq Tool Use Overview: https://console.groq.com/docs/tool-use/overview
- Groq Local Tool Calling: https://console.groq.com/docs/tool-use/local-tool-calling
- Python Documentation: https://docs.python.org/3/
- Streamlit Documentation: https://docs.streamlit.io/
- psutil Documentation: https://psutil.readthedocs.io/

## Author

**Priya Naik**

GitHub: https://github.com/Priya-1234-lab

Project Repository: https://github.com/Priya-1234-lab/linux-hardware-ai-assistant

Screen Recording link: https://drive.google.com/file/d/1gFYDU2UB3yLk3n0Y2EiksnPNP2jiJkWs/view?usp=sharing

Published link : https://linux-hardware-ai-assistant-6nqvqmqzgjlragzzfot69d.streamlit.app/?utm_source=chatgpt.com

---

**Hardware AI Assistant – Ask questions. Inspect hardware. Get evidence-based answers.**
