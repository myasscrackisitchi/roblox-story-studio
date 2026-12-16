package com.example.aivideogenerator

import com.squareup.moshi.Json
import com.squareup.moshi.JsonClass
import com.squareup.moshi.Moshi
import com.squareup.moshi.kotlin.reflect.KotlinJsonAdapterFactory
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.moshi.MoshiConverterFactory
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path
import java.util.concurrent.TimeUnit

@JsonClass(generateAdapter = false)
data class GenerateRequest(
    val prompt: String,
    @Json(name = "aspect_ratio") val aspectRatio: String,
)

@JsonClass(generateAdapter = false)
data class GenerateResponse(val id: String)

@JsonClass(generateAdapter = false)
data class JobResponse(
    val id: String,
    val status: String,
    @Json(name = "video_url") val videoUrl: String?,
    val error: String?,
)

@JsonClass(generateAdapter = false)
data class ChatMessage(
    val role: String,
    val content: String,
)

@JsonClass(generateAdapter = false)
data class ChatRequest(
    val messages: List<ChatMessage>,
)

@JsonClass(generateAdapter = false)
data class ChatResponse(
    val reply: String,
)

interface VideoApi {
    @POST("api/generate")
    suspend fun generate(@Body request: GenerateRequest): GenerateResponse

    @GET("api/jobs/{jobId}")
    suspend fun getJob(@Path("jobId") jobId: String): JobResponse

    @POST("api/chat")
    suspend fun chat(@Body request: ChatRequest): ChatResponse
}

object ApiClient {
    private val moshi = Moshi.Builder()
        .add(KotlinJsonAdapterFactory())
        .build()

    private val httpClient = OkHttpClient.Builder()
        .apply {
            if (BuildConfig.DEBUG) {
                addInterceptor(
                    HttpLoggingInterceptor().apply {
                        level = HttpLoggingInterceptor.Level.BASIC
                    }
                )
            }
        }
        .connectTimeout(30, TimeUnit.SECONDS)
        .readTimeout(60, TimeUnit.SECONDS)
        .build()

    val service: VideoApi = Retrofit.Builder()
        .baseUrl(BuildConfig.BACKEND_BASE_URL)
        .client(httpClient)
        .addConverterFactory(MoshiConverterFactory.create(moshi))
        .build()
        .create(VideoApi::class.java)
}
