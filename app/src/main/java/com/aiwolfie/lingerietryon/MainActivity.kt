package com.aiwolfie.lingerietryon

import android.content.Context
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.asRequestBody
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.io.File
import java.util.concurrent.TimeUnit

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { TryOnScreen() }
    }
}

@Composable
private fun TryOnScreen() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var model by remember { mutableStateOf<Uri?>(null) }
    var product by remember { mutableStateOf<Uri?>(null) }
    var result by remember { mutableStateOf<String?>(null) }
    var prompt by remember { mutableStateOf("") }
    var backend by remember { mutableStateOf("http://10.0.2.2:8000") }
    var status by remember { mutableStateOf("Pilih foto model dewasa dan foto produk.") }
    var busy by remember { mutableStateOf(false) }
    val pickModel = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { model = it }
    val pickProduct = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { product = it }

    MaterialTheme {
        Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("LINGERIE VIRTUAL TRY-ON", style = MaterialTheme.typography.headlineSmall)
            OutlinedTextField(backend, { backend = it }, label = { Text("Backend URL") }, modifier = Modifier.fillMaxWidth())
            Button(onClick = { pickModel.launch("image/*") }, modifier = Modifier.fillMaxWidth()) { Text(if (model == null) "Pilih foto model" else "Ganti foto model") }
            model?.let { AsyncImage(it, "Foto model", Modifier.fillMaxWidth().height(180.dp)) }
            Button(onClick = { pickProduct.launch("image/*") }, modifier = Modifier.fillMaxWidth()) { Text(if (product == null) "Pilih foto produk" else "Ganti foto produk") }
            product?.let { AsyncImage(it, "Foto produk", Modifier.fillMaxWidth().height(180.dp)) }
            Button(enabled = !busy && model != null && product != null, onClick = {
                scope.launch {
                    busy = true
                    try { result = Api.tryOn(context, backend, model!!, product!!); status = "Try-on selesai." }
                    catch (e: Exception) { status = e.message ?: "Gagal memproses gambar." }
                    finally { busy = false }
                }
            }, modifier = Modifier.fillMaxWidth()) { Text(if (busy) "Memproses..." else "TRANSFER OUTFIT") }
            Text(status)
            result?.let { url ->
                AsyncImage(url, "Hasil virtual try-on", Modifier.fillMaxWidth().height(360.dp))
                OutlinedTextField(prompt, { prompt = it }, label = { Text("Prompt revisi") }, modifier = Modifier.fillMaxWidth(), minLines = 3)
                Button(enabled = !busy && prompt.isNotBlank(), onClick = {
                    scope.launch {
                        busy = true
                        try { result = Api.revise(backend, result!!, prompt); prompt = ""; status = "Revisi selesai." }
                        catch (e: Exception) { status = e.message ?: "Revisi gagal." }
                        finally { busy = false }
                    }
                }, modifier = Modifier.fillMaxWidth()) { Text("TERAPKAN REVISI") }
            }
            Text("Gunakan foto orang dewasa dengan persetujuan. Untuk katalog fashion non-eksplisit.")
        }
    }
}

private object Api {
    private val client = OkHttpClient.Builder().connectTimeout(30, TimeUnit.SECONDS).readTimeout(180, TimeUnit.SECONDS).build()
    suspend fun tryOn(ctx: Context, base: String, model: Uri, product: Uri): String = withContext(Dispatchers.IO) {
        val m = copy(ctx, model, "model")
        val p = copy(ctx, product, "product")
        val body = MultipartBody.Builder().setType(MultipartBody.FORM)
            .addFormDataPart("model", m.name, m.asRequestBody("image/*".toMediaType()))
            .addFormDataPart("product", p.name, p.asRequestBody("image/*".toMediaType())).build()
        post(base.trimEnd('/') + "/try-on", body)
    }
    suspend fun revise(base: String, image: String, prompt: String): String = withContext(Dispatchers.IO) {
        val body = JSONObject().put("image_url", image).put("prompt", prompt).toString().toRequestBody("application/json".toMediaType())
        post(base.trimEnd('/') + "/revise", body)
    }
    private fun post(url: String, body: okhttp3.RequestBody): String {
        val req = Request.Builder().url(url).post(body).build()
        client.newCall(req).execute().use { res ->
            val text = res.body?.string().orEmpty()
            check(res.isSuccessful) { "HTTP ${res.code}: $text" }
            return JSONObject(text).getString("result_url")
        }
    }
    private fun copy(ctx: Context, uri: Uri, prefix: String): File {
        val file = File.createTempFile(prefix, ".img", ctx.cacheDir)
        ctx.contentResolver.openInputStream(uri).use { input -> requireNotNull(input); file.outputStream().use { input.copyTo(it) } }
        return file
    }
}
