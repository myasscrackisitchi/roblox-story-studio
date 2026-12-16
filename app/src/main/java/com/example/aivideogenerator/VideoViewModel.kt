package com.example.aivideogenerator

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class VideoUiState(
    val isGenerating: Boolean = false,
    val hasError: Boolean = false,
    val message: String? = null,
    val videoUrl: String? = null,
)

class VideoViewModel : ViewModel() {
    private val _state = MutableStateFlow(VideoUiState())
    val state: StateFlow<VideoUiState> = _state.asStateFlow()

    fun generate(prompt: String, aspectRatio: String) {
        val cleanPrompt = prompt.trim()
        if (cleanPrompt.length < 3) return

        viewModelScope.launch {
            _state.update {
                it.copy(
                    isGenerating = true,
                    hasError = false,
                    message = "Starting video generation...",
                    videoUrl = null,
                )
            }

            try {
                val started = ApiClient.service.generate(
                    GenerateRequest(cleanPrompt, aspectRatio)
                )

                repeat(120) { attempt ->
                    delay(if (attempt == 0) 3_000 else 5_000)
                    val job = ApiClient.service.getJob(started.id)
                    when (job.status.lowercase()) {
                        "succeeded" -> {
                            val url = job.videoUrl
                            if (url.isNullOrBlank()) {
                                _state.update {
                                    it.copy(
                                        isGenerating = false,
                                        hasError = true,
                                        message = "The provider finished without a video URL.",
                                    )
                                }
                            } else {
                                _state.update {
                                    it.copy(
                                        isGenerating = false,
                                        hasError = false,
                                        message = "Video ready",
                                        videoUrl = url,
                                    )
                                }
                            }
                            return@launch
                        }

                        "failed", "canceled" -> {
                            _state.update {
                                it.copy(
                                    isGenerating = false,
                                    hasError = true,
                                    message = job.error ?: "Video generation failed.",
                                )
                            }
                            return@launch
                        }

                        else -> _state.update {
                            it.copy(message = "Generating... ${(attempt + 1) * 5}s")
                        }
                    }
                }

                _state.update {
                    it.copy(
                        isGenerating = false,
                        hasError = true,
                        message = "Generation timed out. Please try again.",
                    )
                }
            } catch (exception: Exception) {
                _state.update {
                    it.copy(
                        isGenerating = false,
                        hasError = true,
                        message = exception.message ?: "Unable to generate video.",
                    )
                }
            }
        }
    }
}
