const aiIndicator = document.querySelector('#ai-indicator');
const aiStatus = document.querySelector('#ai-status');
const aiTest = document.querySelector('#ai-test');
const aiResult = document.querySelector('#ai-result');
const providerForm = document.querySelector('#ai-provider-form');
const providerSelect = document.querySelector('#ai-provider');
const modelInput = document.querySelector('#ollama-model');
let aiCheck = null;
let aiError = '';

function setAIIndicator(state, label) {
  aiIndicator.dataset.state = state;
  aiIndicator.querySelector('span').textContent = label;
  aiIndicator.disabled = state === 'checking';
}

function showOllamaOptions() {
  const hidden = providerSelect.value !== 'ollama';
  document.querySelector('#ollama-model-label').classList.toggle('hidden', hidden);
  document.querySelector('#ollama-help').classList.toggle('hidden', hidden);
  document.querySelector('#gemini-help').classList.toggle('hidden', providerSelect.value !== 'gemini');
  modelInput.disabled = hidden;
}
providerSelect.addEventListener('change', showOllamaOptions);
providerForm.addEventListener('submit', async event => {
  event.preventDefault();
  aiResult.textContent = 'Saving...';
  try {
    await api('ai/provider', {provider:providerSelect.value, model:modelInput.value.trim()});
    if (aiCheck) await aiCheck;
    aiResult.textContent = 'AI provider saved.';
    checkAIConnection();
  } catch (error) { aiResult.textContent = error.message; }
});

function checkAIConnection() {
  if (aiCheck) return aiCheck;
  aiError = '';
  aiIndicator.title = 'Check AI connection';
  setAIIndicator('checking', 'Checking AI...');
  aiCheck = (async () => {
    try {
      const config = await api('ai/status');
      providerSelect.value = config.provider;
      modelInput.value = config.ollama_model;
      showOllamaOptions();
      aiTest.disabled = !config.configured;
      if (!config.configured) {
        aiStatus.textContent = 'Demo mode · AI not configured';
        setAIIndicator('demo', 'AI demo');
        return false;
      }
      aiStatus.textContent = 'AI configured';
      const model = document.createElement('span');
      model.textContent = ' · ' + config.model;
      model.dataset.i18nSkip = '';
      aiStatus.append(model);
      await api('ai/test', {});
      setAIIndicator('online', 'AI online');
      return true;
    } catch (error) {
      aiError = error.message || 'Could not connect to the AI provider.';
      aiIndicator.title = aiError;
      aiResult.textContent = aiError;
      setAIIndicator('offline', 'AI offline');
      return false;
    }
  })().finally(() => { aiCheck = null; });
  return aiCheck;
}

aiIndicator.addEventListener('click', async () => {
  const connected = await checkAIConnection();
  if (!connected && aiError) notify(window.tr?.(aiError) || aiError);
});
aiTest.addEventListener('click', async () => {
  aiTest.disabled = true;
  aiResult.textContent = 'Testing connection...';
  const connected = await checkAIConnection();
  aiResult.textContent = connected ? 'Connection successful.' : aiError || 'AI is not configured. Run python configure_ai.py and restart StudyBuddy.';
  aiTest.disabled = aiIndicator.dataset.state === 'demo';
});
checkAIConnection();
