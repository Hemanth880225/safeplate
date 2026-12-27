// Speech to text with the browser's own recogniser (Chrome sends the audio to Google to do it).
// It only fills the message box: nothing is sent until the user presses Send,
// so a misheard word cannot place an order.
import { useEffect, useRef, useState } from "react";

const recogniser = () => window.SpeechRecognition || window.webkitSpeechRecognition;

const PROBLEMS = {
  "not-allowed": "The microphone is blocked. Allow it in your browser to speak your message.",
  "audio-capture": "No microphone was found.",
  network: "Voice typing needs an internet connection.",
};

export default function useVoice(onText, onProblem) {
  const [listening, setListening] = useState(false);
  const current = useRef(null);

  function stop() {
    if (!current.current) return;
    current.current.onresult = null; // a late result must not refill a sent message
    current.current.abort();
    current.current = null;
    setListening(false);
  }

  function start(typed) {
    const Recognition = recogniser();
    const listener = new Recognition();
    listener.lang = "en-IN";
    listener.interimResults = true; // show the words while the person is still speaking
    listener.onresult = (event) => {
      const heard = Array.from(event.results, (result) => result[0].transcript).join("");
      onText(`${typed} ${heard}`.trim().slice(0, 1000));
    };
    listener.onerror = (event) => PROBLEMS[event.error] && onProblem(PROBLEMS[event.error]);
    listener.onend = () => {
      current.current = null;
      setListening(false);
    };
    current.current = listener;
    setListening(true);
    listener.start();
  }

  useEffect(() => stop, []); // leaving the page turns the microphone off

  return {
    supported: Boolean(recogniser()),
    listening,
    stop,
    toggle: (typed) => (current.current ? stop() : start(typed)),
  };
}
