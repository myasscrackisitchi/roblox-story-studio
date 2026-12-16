package com.example.aivideogenerator

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class ChatUiState(
    val messages: List<ChatMessage> = emptyList(),
    val isSending: Boolean = false,
    val error: String? = null,
)

class ChatViewModel : ViewModel() {
    private val _state = MutableStateFlow(ChatUiState())
    val state: StateFlow<ChatUiState> = _state.asStateFlow()

    fun send(message: String) {
        val text = message.trim()
        if (text.isEmpty() || text.length > 4000 || _state.value.isSending) return

        val userMessage = ChatMessage(role = "user", content = text)
        val conversation = (_state.value.messages + userMessage).takeLast(40)
        _state.update {
            it.copy(messages = conversation, isSending = true, error = null)
        }

        viewModelScope.launch {
            try {
                val response = ApiClient.service.chat(ChatRequest(conversation))
                _state.update {
                    it.copy(
                        messages = it.messages + ChatMessage(
                            role = "assistant",
                            content = response.reply,
                        ),
                        isSending = false,
                    )
                }
            } catch (exception: Exception) {
                _state.update {
                    it.copy(
                        isSending = false,
                        error = exception.message ?: "Unable to reach the chat service.",
                    )
                }
            }
        }
    }
}
