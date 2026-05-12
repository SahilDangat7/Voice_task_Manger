import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_URL,
  headers: { 'Content-Type': 'application/json' },
});

export const sendTranscript = async (transcript, conversationHistory = []) => {
  const response = await api.post('/transcript', {
    transcript,
    conversation_history: conversationHistory,
  });
  return response.data;
};

export const getTasks = async () => {
  const response = await api.get('/tasks');
  return response.data;
};