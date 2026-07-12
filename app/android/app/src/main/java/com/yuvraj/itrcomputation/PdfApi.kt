package com.yuvraj.itrcomputation

import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.IOException
import java.io.InputStream
import java.util.concurrent.TimeUnit

object PdfApi {
    private const val MAX_JSON_BYTES = 10 * 1024 * 1024

    private val client = OkHttpClient.Builder()
        .connectTimeout(20, TimeUnit.SECONDS)
        .readTimeout(90, TimeUnit.SECONDS)
        .writeTimeout(30, TimeUnit.SECONDS)
        .build()

    data class Result(val file: File, val form: String?, val assessmentYear: String?)

    data class Inspection(
        val form: String,
        val assessmentYear: String,
        val taxpayerName: String,
        val maskedPan: String,
        val valid: Boolean,
        val errorCount: Int,
        val warningCount: Int,
    )

    suspend fun inspect(context: Context, source: Uri, baseUrl: String): Inspection = withContext(Dispatchers.IO) {
        val (displayName, bytes) = readSource(context, source)
        val request = Request.Builder()
            .url(endpoint(baseUrl, "/v1/inspect"))
            .post(multipart(displayName, bytes))
            .header("Accept", "application/json")
            .build()
        client.newCall(request).execute().use { response ->
            val body = response.body?.string() ?: throw IOException("The server returned an empty response.")
            if (!response.isSuccessful) throw IOException("Validation failed (${response.code}): ${body.take(500)}")
            val json = JSONObject(body)
            Inspection(
                form = json.optString("form_name", "ITR"),
                assessmentYear = json.optString("assessment_year", "-"),
                taxpayerName = json.optString("taxpayer_name", "Not available"),
                maskedPan = json.optString("masked_pan", "Not available"),
                valid = json.optBoolean("valid", false),
                errorCount = json.optJSONArray("errors")?.length() ?: 0,
                warningCount = json.optJSONArray("warnings")?.length() ?: 0,
            )
        }
    }

    suspend fun generate(context: Context, source: Uri, baseUrl: String): Result = withContext(Dispatchers.IO) {
        val (displayName, bytes) = readSource(context, source)
        val request = Request.Builder()
            .url(endpoint(baseUrl, "/v1/generate"))
            .post(multipart(displayName, bytes))
            .header("Accept", "application/pdf")
            .build()

        client.newCall(request).execute().use { response ->
            val body = response.body ?: throw IOException("The server returned an empty response.")
            if (!response.isSuccessful) {
                val message = body.string().take(500)
                throw IOException("Generation failed (${response.code}): $message")
            }
            val pdfBytes = body.bytes()
            require(pdfBytes.size > 5 && pdfBytes.copyOfRange(0, 5).decodeToString() == "%PDF-") {
                "The server response was not a valid PDF."
            }
            val generatedDir = File(context.cacheDir, "generated").apply { mkdirs() }
            generatedDir.listFiles()?.forEach { it.delete() }
            val form = response.header("X-ITR-Form")
            val year = response.header("X-Assessment-Year")
            val safeForm = form?.lowercase()?.replace("-", "") ?: "itr"
            val safeYear = year?.replace(Regex("[^0-9-]"), "") ?: "computation"
            val output = File(generatedDir, "${safeForm}_computation_${safeYear}.pdf")
            output.writeBytes(pdfBytes)
            Result(output, form, year)
        }
    }

    private fun readSource(context: Context, source: Uri): Pair<String, ByteArray> {
        val displayName = queryDisplayName(context, source) ?: "return.json"
        val bytes = context.contentResolver.openInputStream(source)?.use(::readBounded)
            ?: throw IOException("Unable to read the selected file.")
        return displayName to bytes
    }

    private fun endpoint(baseUrl: String, path: String): String {
        val value = baseUrl.trim().trimEnd('/') + path
        require(value.startsWith("https://") || value.startsWith("http://10.0.2.2")) {
            "Use an HTTPS API URL. HTTP is allowed only for the Android emulator at 10.0.2.2."
        }
        return value
    }

    private fun multipart(displayName: String, bytes: ByteArray) = MultipartBody.Builder()
        .setType(MultipartBody.FORM)
        .addFormDataPart(
            "file",
            displayName,
            bytes.toRequestBody("application/json; charset=utf-8".toMediaType()),
        )
        .build()

    private fun queryDisplayName(context: Context, uri: Uri): String? {
        return context.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)
            ?.use { cursor ->
                if (!cursor.moveToFirst()) return@use null
                cursor.getString(cursor.getColumnIndexOrThrow(OpenableColumns.DISPLAY_NAME))
            }
    }

    private fun readBounded(input: InputStream): ByteArray {
        val output = ByteArrayOutputStream()
        val buffer = ByteArray(16 * 1024)
        var total = 0
        while (true) {
            val read = input.read(buffer)
            if (read < 0) break
            total += read
            require(total <= MAX_JSON_BYTES) { "The selected JSON exceeds the 10 MB limit." }
            output.write(buffer, 0, read)
        }
        return output.toByteArray()
    }
}
