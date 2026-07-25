import { useState, useEffect, useRef, useCallback } from 'react';
import { sendTranscript, getTasks } from '../services/api';

const WAKE_WORD = 'hey jarvis';
const WAKE_VARIANTS = ['hey jarvis', 'hey travis', 'jarvis', 'hey service', 'hey davis'];

// ElevenLabs config
const ELEVENLABS_API_KEY = import.meta.env.VITE_ELEVENLABS_API_KEY;
const ELEVENLABS_VOICE_ID = 'pNInz6obpgDQGcFmaJgB'; // Adam

export const useVoiceAssistant = () => {
  const [status, setStatus] = useState('idle');
  const [transcript, setTranscript] = useState('');
  const [interimTranscript, setInterimTranscript] = useState('');
  const [tasks, setTasks] = useState([]);
  const [conversation, setConversation] = useState([]);
  const [conversationHistory, setConversationHistory] = useState([]);
  const [error, setError] = useState(null);
  const [isWakeWordMode, setIsWakeWordMode] = useState(true);
  const [pendingConfirmation, setPendingConfirmation] = useState(null);

  const recognitionRef = useRef(null);
  const wakeRecognitionRef = useRef(null);
  const isSpeakingRef = useRef(false);
  const isListeningRef = useRef(false);
  const isProcessingRef = useRef(false);
  const isWakeWordModeRef = useRef(true);
  const conversationHistoryRef = useRef([]);
  const audioRef = useRef(null); // currently playing ElevenLabs audio

  const isBrowserSupported = 'SpeechRecognition' in window || 'webkitSpeechRecognition' in window;
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

  useEffect(() => { isWakeWordModeRef.current = isWakeWordMode; }, [isWakeWordMode]);
  useEffect(() => { conversationHistoryRef.current = conversationHistory; }, [conversationHistory]);
  useEffect(() => { loadTasks(); }, []);

  const loadTasks = async () => {
    try {
      const data = await getTasks();
      setTasks(data);
    } catch (e) {
      console.error('Failed to load tasks:', e);
    }
  };

  const stopSpeaking = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.src = '';
      audioRef.current = null;
    }
    isSpeakingRef.current = false;
  }, []);

  const speak = useCallback(async (text, onEnd) => {
    stopSpeaking();

    // Fallback to browser TTS if no API key
    if (!ELEVENLABS_API_KEY) {
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 1.05;
      utterance.pitch = 1.0;
      utterance.volume = 1.0;
      const voices = window.speechSynthesis.getVoices();
      const preferred =
        voices.find(v => v.name.includes('Google') && v.lang.startsWith('en')) ||
        voices.find(v => v.lang.startsWith('en-US'));
      if (preferred) utterance.voice = preferred;
      utterance.onstart = () => { isSpeakingRef.current = true; setStatus('speaking'); };
      utterance.onend = () => { isSpeakingRef.current = false; setStatus('idle'); if (onEnd) onEnd(); };
      utterance.onerror = (e) => {
        if (e.error === 'interrupted' || e.error === 'canceled') { isSpeakingRef.current = false; return; }
        isSpeakingRef.current = false; setStatus('idle'); if (onEnd) onEnd();
      };
      window.speechSynthesis.speak(utterance);
      return;
    }

    try {
      isSpeakingRef.current = true;
      setStatus('speaking');

      const response = await fetch(
        `https://api.elevenlabs.io/v1/text-to-speech/${ELEVENLABS_VOICE_ID}/stream`,
        {
          method: 'POST',
          headers: {
            'xi-api-key': ELEVENLABS_API_KEY,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            text,
            model_id: 'eleven_turbo_v2_5',   // fastest + best quality
            voice_settings: {
              stability: 0.45,               // slight variation = more natural
              similarity_boost: 0.85,
              style: 0.35,                   // adds character without overdoing it
              use_speaker_boost: true,
            },
          }),
        }
      );

      if (!response.ok) {
        throw new Error(`ElevenLabs error: ${response.status}`);
      }

      const blob = await response.blob();
      const url  = URL.createObjectURL(blob);
      const audio = new Audio(url);
      audioRef.current = audio;

      audio.onended = () => {
        isSpeakingRef.current = false;
        setStatus('idle');
        URL.revokeObjectURL(url);
        audioRef.current = null;
        if (onEnd) onEnd();
      };

      audio.onerror = () => {
        isSpeakingRef.current = false;
        setStatus('idle');
        URL.revokeObjectURL(url);
        audioRef.current = null;
        if (onEnd) onEnd();
      };

      await audio.play();

    } catch (e) {
      console.error('ElevenLabs TTS error:', e);
      isSpeakingRef.current = false;
      setStatus('idle');
      if (onEnd) onEnd();
    }
  }, [stopSpeaking]);

  const stopListening = useCallback(() => {
    if (recognitionRef.current) {
      try { recognitionRef.current.abort(); } catch (e) {}
      recognitionRef.current = null;
    }
    isListeningRef.current = false;
  }, []);

  const startListening = useCallback(() => {
    if (!isBrowserSupported) {
      setError('Speech recognition not supported. Please use Chrome.');
      return;
    }
    if (isListeningRef.current) return;

    stopListening();

    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.lang = 'en-US';
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
      isListeningRef.current = true;
      setStatus('listening');
      setInterimTranscript('');
    };

    recognition.onresult = (event) => {
      let interim = '';
      let final = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        if (event.results[i].isFinal) final += event.results[i][0].transcript;
        else interim += event.results[i][0].transcript;
      }
      setInterimTranscript(interim);
      if (final.trim()) {
        setTranscript(final.trim());
        isListeningRef.current = false;
        processUserInput(final.trim());
      }
    };

    recognition.onerror = (event) => {
      isListeningRef.current = false;
      if (event.error === 'aborted') return;
      if (event.error === 'no-speech') {
        setStatus('idle');
        setIsWakeWordMode(true);
        return;
      }
      if (event.error === 'not-allowed') {
        setError('Microphone access denied. Please allow microphone in browser settings.');
      } else {
        setError(`Mic error: ${event.error}`);
      }
      setStatus('idle');
    };

    recognition.onend = () => {
      isListeningRef.current = false;
      setInterimTranscript('');
    };

    recognitionRef.current = recognition;
    try {
      recognition.start();
    } catch (e) {
      console.error('Recognition start error:', e);
      isListeningRef.current = false;
      setStatus('idle');
    }
  }, [isBrowserSupported]);

  const startWakeWordListening = useCallback(() => {
    if (!isBrowserSupported) return;

    if (wakeRecognitionRef.current) {
      try { wakeRecognitionRef.current.abort(); } catch (e) {}
      wakeRecognitionRef.current = null;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'en-US';

    recognition.onresult = (event) => {
      if (!isWakeWordModeRef.current) return;
      if (isSpeakingRef.current || isProcessingRef.current || isListeningRef.current) return;

      const text = Array.from(event.results)
        .map(r => r[0].transcript.toLowerCase())
        .join(' ');

      if (WAKE_VARIANTS.some(v => text.includes(v))) {
        try { recognition.abort(); } catch (e) {}
        wakeRecognitionRef.current = null;
        setIsWakeWordMode(false);
        isWakeWordModeRef.current = false;
        speak("Yes, I'm listening.", () => startListening());
      }
    };

    recognition.onend = () => {
      if (isWakeWordModeRef.current) {
        setTimeout(() => {
          if (isWakeWordModeRef.current && !isListeningRef.current) startWakeWordListening();
        }, 200);
      }
    };

    recognition.onerror = (event) => {
      if (event.error === 'not-allowed') {
        setError('Microphone access denied. Please allow microphone access.');
        return;
      }
      if (isWakeWordModeRef.current) setTimeout(() => startWakeWordListening(), 500);
    };

    wakeRecognitionRef.current = recognition;
    try {
      recognition.start();
      setStatus('wake_listen');
    } catch (e) {
      setError('Could not start microphone. Please refresh and allow access.');
    }
  }, [isBrowserSupported, speak, startListening]);

  const processUserInput = useCallback(async (text) => {
    if (!text.trim() || isProcessingRef.current) return;

    isProcessingRef.current = true;
    setStatus('processing');

    const userMsg = { role: 'user', content: text, timestamp: new Date() };
    setConversation(prev => [...prev, userMsg]);

    try {
      const result = await sendTranscript(text, conversationHistoryRef.current);

      setConversationHistory(prev => {
        const updated = [
          ...prev,
          { role: 'user', content: text },
          {
            role: 'assistant',
            content: result.llm_response
              ? JSON.stringify(result.llm_response)
              : result.spoken_response,
          },
        ].slice(-20);
        conversationHistoryRef.current = updated;
        return updated;
      });

      setConversation(prev => [...prev, {
        role: 'assistant',
        content: result.spoken_response,
        action: result.action,
        performed_action: result.performed_action,
        timestamp: new Date(),
        ...(result.news && { news: result.news, topic: result.topic }),
        ...(result.rate_data && { rate_data: result.rate_data }),
        ...(result.wiki && { wiki: result.wiki }),
        ...(result.weather_ml && { weather_ml: result.weather_ml }),
        ...(result.wiki && { wiki: result.wiki }),
        ...(result.weather_ml && { weather_ml: result.weather_ml }),
        ...(result.emails && { emails: result.emails }),
        ...(result.events && { events: result.events }),
        ...(result.draft && { draft: result.draft }),
        ...(result.busy && { busy: result.busy }),
        ...(result.search && { search: result.search }),
        ...(result.doc_result && { doc_result: result.doc_result }),
        ...(result.documents && { documents: result.documents }),
      }]);

      if (result.tasks) setTasks(result.tasks);

      if (result.action === 'confirm_delete') {
        setPendingConfirmation(result.confirmation_target_id);
      } else {
        setPendingConfirmation(null);
      }

      speak(result.spoken_response, () => {
        isProcessingRef.current = false;
        setTimeout(() => {
          if (!isSpeakingRef.current && !isProcessingRef.current) startListening();
        }, 300);
      });

    } catch (e) {
      console.error('Process error:', e);
      const errMsg = 'Sorry, I had trouble connecting. Please try again.';
      setConversation(prev => [...prev, { role: 'assistant', content: errMsg, timestamp: new Date() }]);
      speak(errMsg, () => {
        isProcessingRef.current = false;
        setIsWakeWordMode(true);
        startWakeWordListening();
      });
    }
  }, [speak, startListening, startWakeWordListening]);

  const handleInterruption = useCallback(() => {
    stopSpeaking();
    stopListening();
    isProcessingRef.current = false;
    setTimeout(() => startListening(), 150);
  }, [stopSpeaking, stopListening, startListening]);

  const activateManually = useCallback(() => {
    if (isSpeakingRef.current) {
      handleInterruption();
    } else if (!isListeningRef.current && !isProcessingRef.current) {
      stopSpeaking();
      setIsWakeWordMode(false);
      isWakeWordModeRef.current = false;
      if (wakeRecognitionRef.current) {
        try { wakeRecognitionRef.current.abort(); } catch (e) {}
        wakeRecognitionRef.current = null;
      }
      startListening();
    }
  }, [handleInterruption, stopSpeaking, startListening]);

  const resetConversation = useCallback(() => {
    setConversation([]);
    setConversationHistory([]);
    conversationHistoryRef.current = [];
    setTranscript('');
    setInterimTranscript('');
    setPendingConfirmation(null);
  }, []);

  return {
    status, transcript, interimTranscript, tasks, conversation,
    error, isWakeWordMode, isBrowserSupported, pendingConfirmation,
    startWakeWordListening, startListening, activateManually,
    stopSpeaking, resetConversation, handleInterruption,
  };
};