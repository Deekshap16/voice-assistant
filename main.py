import os
import webbrowser
import datetime
import requests
import pyttsx3
import speech_recognition as sr
from transformers import AutoModelForCausalLM, AutoTokenizer
from tkinter import Tk, Text, Button, Scrollbar, END
from threading import Thread
import time
import ctypes
from deep_translator import GoogleTranslator

# Initialize the text-to-speech engine
engine = pyttsx3.init()

def speak(text):
    """Speak the given text."""
    engine.say(text)
    engine.runAndWait()

# Load DialoGPT model and tokenizer
print("Loading NLP model...")
tokenizer = AutoTokenizer.from_pretrained("microsoft/DialoGPT-medium")
model = AutoModelForCausalLM.from_pretrained("microsoft/DialoGPT-medium")
print("NLP model loaded.")

# To keep track of the last opened tabs
tabs_opened = []

# Multi-language support with translation
def translate_text(text, dest_language="en"):
    """Translate text to the desired language."""
    try:
        return GoogleTranslator(source="auto", target=dest_language).translate(text)
    except Exception as e:
        return f"Translation error: {e}"

def detect_language(text):
    """Detect the language of the input text."""
    try:
        # deep-translator auto-detects, so just return 'auto' or 'en'
        return "auto"
    except Exception as e:
        return "en"  # Default to English if detection fails

def get_weather():
    """Fetch weather information from OpenWeather API."""
    API_KEY = "your_openweather_api_key"  # Replace with your OpenWeather API key
    CITY = "your_city"  # Replace with your city
    url = f"http://api.openweathermap.org/data/2.5/weather?q={CITY}&appid={API_KEY}&units=metric"
    
    try:
        response = requests.get(url)
        data = response.json()
        if data["cod"] == 200:
            temp = data["main"]["temp"]
            description = data["weather"][0]["description"]
            return f"The current temperature in {CITY} is {temp}°C with {description}."
        else:
            return "I couldn't fetch the weather information. Please check the API key and city name."
    except Exception as e:
        return f"An error occurred while fetching weather information: {e}"

def process_query(query):
    """Process the query and perform actions or generate a response."""
    global tabs_opened

    # Detect and handle multi-language queries
    language = detect_language(query)
    if language != "en":
        query = translate_text(query, dest_language="en")

    if "open" in query:
        if "notepad" in query:
            speak("Opening Notepad")
            os.system("notepad")
        elif "calculator" in query:
            speak("Opening Calculator")
            os.system("calc")
        elif "browser" in query:
            speak("Opening web browser")
            webbrowser.open("https://www.google.com")
        else:
            speak("I cannot open that application.")
        return "Command executed."

    elif "close browser" in query:
        if tabs_opened:
            speak("Closing the browser tabs I opened.")
            os.system("taskkill /im brave.exe /f")
            tabs_opened = []
        else:
            speak("No browser tabs to close.")
        return "Browser closed."

    elif "sleep mode" in query:
        speak("Putting the system into sleep mode.")
        ctypes.windll.powrprof.SetSuspendState(0, 1, 0)
        return "System is going to sleep."

    elif "weather" in query:
        speak("Fetching weather information...")
        return get_weather()

    elif "time" in query:
        current_time = datetime.datetime.now().strftime("%I:%M %p")
        return f"The current time is {current_time}."

    elif "date" in query:
        today_date = datetime.date.today().strftime("%B %d, %Y")
        return f"Today's date is {today_date}."

    elif "goodbye" in query or "exit" in query:
        speak("Goodbye! Glad to be of help.")
        return "Goodbye"

    else:
        # Use NLP model for conversational response
        input_ids = tokenizer.encode(query, return_tensors="pt")
        output = model.generate(input_ids, max_length=100, pad_token_id=tokenizer.eos_token_id)
        response = tokenizer.decode(output[0], skip_special_tokens=True)

        # Translate response back to original language if needed
        if language != "en":
            response = translate_text(response, dest_language=language)

        return response

def listen_for_commands():
    """Continuously listen for commands after activation."""
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=1)
        while True:
            try:
                audio = recognizer.listen(source, timeout=None, phrase_time_limit=10)
                query = recognizer.recognize_google(audio).lower()
                chat_window.insert(END, f"You: {query}\n")
                chat_window.see(END)
                response = process_query(query)
                if "goodbye" in query or "exit" in query:
                    chat_window.insert(END, f"Assistant: {response}\n")
                    chat_window.see(END)
                    speak(response)
                    break
                chat_window.insert(END, f"Assistant: {response}\n")
                chat_window.see(END)
                speak(response)
            except sr.UnknownValueError:
                chat_window.insert(END, "Assistant: Sorry, I couldn't understand that.\n")
                chat_window.see(END)
            except sr.RequestError:
                chat_window.insert(END, "Assistant: There was an issue with the recognition service.\n")
                chat_window.see(END)
            except Exception as e:
                chat_window.insert(END, f"Assistant: An unexpected error occurred: {e}\n")
                chat_window.see(END)

def hotword_listener():
    """Continuously listen for the hotword 'Assistant' to activate the assistant."""
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=1)
        while True:
            try:
                audio = recognizer.listen(source, timeout=None, phrase_time_limit=5)
                detected_word = recognizer.recognize_google(audio).lower()
                if "assistant" in detected_word:
                    chat_window.insert(END, "Hotword detected: ASSISTANT\n")
                    chat_window.see(END)
                    speak("I'm listening!")
                    listen_for_commands()
            except sr.UnknownValueError:
                continue
            except sr.RequestError:
                chat_window.insert(END, "Error: Could not connect to the recognition service.\n")
                chat_window.see(END)
                break
            except Exception as e:
                chat_window.insert(END, f"Assistant: An unexpected error occurred: {e}\n")
                chat_window.see(END)

# GUI Setup
root = Tk()
root.title("Voice Assistant")
root.geometry("500x600")
root.config(bg="#282c34")

# Fonts and Colors
font_large = ("Helvetica", 16, "bold")
bg_color = "#282c34"
fg_color = "#ffffff"
button_fg = "#000000"

# Chat Window
chat_window = Text(root, wrap="word", font=font_large, bg=bg_color, fg=fg_color, insertbackground=fg_color)
chat_window.pack(padx=15, pady=15, fill="both", expand=True)

# Scrollbar
scrollbar = Scrollbar(chat_window)
scrollbar.pack(side="right", fill="y")
chat_window.config(yscrollcommand=scrollbar.set)
scrollbar.config(command=chat_window.yview)

# Exit Button
exit_button = Button(root, text="Exit", font=("Arial", 14), bg="#e06c75", fg=button_fg, command=root.quit)
exit_button.pack(padx=15, pady=5)

# Initial Greeting
speak("Hello! Say 'ASSISTANT' to activate me.")
chat_window.insert(END, "Assistant: Hello! Say 'ASSISTANT' to activate me.\n")

# Run the Hotword Listener in a Separate Thread
Thread(target=hotword_listener).start()

# Run the GUI
root.mainloop()
