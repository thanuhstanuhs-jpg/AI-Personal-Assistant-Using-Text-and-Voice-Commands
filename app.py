
import gradio as gr
import wikipedia
import ast
import operator
from deep_translator import GoogleTranslator
from gtts import gTTS
import tempfile
import os

# Safe calculator operations
OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod
}

def calculate(expression):
    def evaluate(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](
                evaluate(node.left), evaluate(node.right)
            )
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = evaluate(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        raise ValueError("Unsupported calculation")

    tree = ast.parse(expression, mode="eval")
    return evaluate(tree.body)

def assistant_reply(message):
    text = message.strip()
    if not text:
        return "Please enter a message."

    lower = text.lower()

    if lower.startswith("calculate "):
        try:
            return f"Answer: {calculate(text[10:])}"
        except Exception:
            return "Sorry, I couldn't calculate that expression."

    if lower.startswith("translate "):
        try:
            # Example: translate hello to French
            parts = text[10:].rsplit(" to ", 1)
            if len(parts) != 2:
                return "Use: translate hello to French"
            return GoogleTranslator(
                source="auto", target=parts[1].strip().lower()
            ).translate(parts[0])
        except Exception:
            return "Translation failed. Please check the language name."

    if lower.startswith("wiki "):
        try:
            return wikipedia.summary(text[5:], sentences=3, auto_suggest=True)
        except Exception:
            return "Sorry, I couldn't find that topic on Wikipedia."

    if any(word in lower for word in ["hello", "hi", "hey"]):
        return "Hello! Welcome to your AI Personal Assistant. How can I help you?"

    if "your name" in lower:
        return "I am your AI Personal Assistant."

    if "time" in lower:
        from datetime import datetime
        return "Current time: " + datetime.now().strftime("%I:%M %p")

    return (
        "I am your AI Personal Assistant. I can help with calculations, "
        "translations and Wikipedia searches. Try 'calculate 25*4', "
        "'translate hello to French', or 'wiki Artificial Intelligence'."
    )

def chat(message, history):
    reply = assistant_reply(message)
    history = history or []
    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": reply})
    return history, ""

def speak(text):
    if not text.strip():
        return None
    try:
        path = tempfile.mktemp(suffix=".mp3")
        gTTS(text=text, lang="en").save(path)
        return path
    except Exception:
        return None

def voice_assistant(audio):
    if audio is None:
        return "Please record your voice first.", None
    try:
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        with sr.AudioFile(audio) as source:
            audio_data = recognizer.record(source)
        question = recognizer.recognize_google(audio_data)
        answer = assistant_reply(question)
        audio_path = speak(answer)
        return f"You said: {question}\n\nAssistant: {answer}", audio_path
    except Exception as error:
        return f"Voice processing failed: {error}", None

with gr.Blocks(title="AI Personal Assistant") as demo:
    gr.Markdown("""
    # 🤖 AI Based Personal Assistant
    ### Your personal assistant using text and voice commands

    Ask questions, calculate, translate, search Wikipedia or speak to the assistant.
    """)

    with gr.Tab("💬 Text Assistant"):
        chatbot = gr.Chatbot(height=400)
        message = gr.Textbox(
            placeholder="Type your message here...",
            label="Your message"
        )
        send = gr.Button("Send", variant="primary")
        clear = gr.Button("Clear Chat")

        send.click(chat, [message, chatbot], [chatbot, message])
        message.submit(chat, [message, chatbot], [chatbot, message])
        clear.click(lambda: ([], ""), outputs=[chatbot, message])

    with gr.Tab("🎤 Voice Assistant"):
        audio_input = gr.Audio(
            sources=["microphone"],
            type="filepath",
            label="Record your voice"
        )
        voice_button = gr.Button("Process Voice", variant="primary")
        voice_output = gr.Textbox(label="Transcript and response", lines=5)
        audio_output = gr.Audio(label="Spoken response", type="filepath")
        voice_button.click(
            voice_assistant,
            inputs=audio_input,
            outputs=[voice_output, audio_output]
        )

    gr.Markdown("""
    ---
    **Available commands:**
    - `calculate 25*4`
    - `translate hello to French`
    - `wiki Artificial Intelligence`
    """)

demo.launch()
