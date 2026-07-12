package com.yuvraj.itrcomputation

import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.OpenableColumns
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CenterAlignedTopAppBar
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedCard
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.core.content.FileProvider
import kotlinx.coroutines.launch
import java.io.File

private val Navy = Color(0xFF1C3446)
private val NavySoft = Color(0xFF29495F)
private val Saffron = Color(0xFFF28C28)
private val Canvas = Color(0xFFF4F7F9)
private val Success = Color(0xFF176B4D)
private val SuccessSurface = Color(0xFFE7F5EF)
private val Error = Color(0xFFB3261E)
private val ErrorSurface = Color(0xFFFCE8E6)
private val InfoSurface = Color(0xFFEAF1F5)

private enum class StatusTone {
    INFO,
    SUCCESS,
    ERROR,
}

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme(
                colorScheme = lightColorScheme(
                    primary = Navy,
                    onPrimary = Color.White,
                    secondary = Saffron,
                    background = Canvas,
                    surface = Color.White,
                    surfaceVariant = InfoSurface,
                ),
            ) {
                GeneratorScreen()
            }
        }
    }

    @Composable
    @OptIn(ExperimentalMaterial3Api::class)
    private fun GeneratorScreen() {
        val context = this
        val preferences = remember { getSharedPreferences("settings", MODE_PRIVATE) }
        val scope = rememberCoroutineScope()
        var selectedUri by rememberSaveable { mutableStateOf<Uri?>(null) }
        var selectedName by rememberSaveable { mutableStateOf<String?>(null) }
        var endpoint by rememberSaveable {
            mutableStateOf(
                preferences.getString("api_url", BuildConfig.DEFAULT_API_BASE_URL)
                    .orEmpty()
                    .ifBlank { BuildConfig.DEFAULT_API_BASE_URL },
            )
        }
        var showAdvanced by rememberSaveable { mutableStateOf(false) }
        var generatedFile by remember { mutableStateOf<File?>(null) }
        var generatedDetails by rememberSaveable { mutableStateOf<String?>(null) }
        var inspectionDetails by rememberSaveable { mutableStateOf<String?>(null) }
        var status by rememberSaveable {
            mutableStateOf("Choose an official ITR-1, ITR-2, ITR-3 or ITR-4 JSON file to begin.")
        }
        var statusTone by rememberSaveable { mutableStateOf(StatusTone.INFO) }
        var isLoading by rememberSaveable { mutableStateOf(false) }

        val filePicker = androidx.activity.compose.rememberLauncherForActivityResult(
            ActivityResultContracts.OpenDocument(),
        ) { uri ->
            if (uri != null) {
                runCatching {
                    contentResolver.takePersistableUriPermission(
                        uri,
                        Intent.FLAG_GRANT_READ_URI_PERMISSION,
                    )
                }
                selectedUri = uri
                selectedName = displayName(uri)
                generatedFile = null
                generatedDetails = null
                inspectionDetails = null
                status = "Checking return type and taxpayer details…"
                statusTone = StatusTone.INFO
                isLoading = true
                scope.launch {
                    runCatching { PdfApi.inspect(context, uri, endpoint) }
                        .onSuccess { inspection ->
                            inspectionDetails =
                                "${inspection.form} • AY ${inspection.assessmentYear} • ${inspection.maskedPan}"
                            status = if (inspection.valid) {
                                "${inspection.taxpayerName}: return validation completed."
                            } else {
                                "${inspection.form} detected with ${inspection.errorCount} validation issue(s). " +
                                    "Tolerant PDF generation remains available."
                            }
                            statusTone = if (inspection.valid) StatusTone.SUCCESS else StatusTone.ERROR
                        }
                        .onFailure {
                            status = friendlyError(it)
                            statusTone = StatusTone.ERROR
                        }
                    isLoading = false
                }
            }
        }
        val saveLauncher = androidx.activity.compose.rememberLauncherForActivityResult(
            ActivityResultContracts.CreateDocument("application/pdf"),
        ) { destination ->
            val source = generatedFile
            if (destination != null && source != null) {
                runCatching {
                    contentResolver.openOutputStream(destination)?.use { output ->
                        source.inputStream().use { it.copyTo(output) }
                    } ?: error("Unable to open the selected destination.")
                }.onSuccess {
                    status = "PDF saved successfully."
                    statusTone = StatusTone.SUCCESS
                }.onFailure {
                    status = it.message ?: "Unable to save the PDF."
                    statusTone = StatusTone.ERROR
                }
            }
        }

        Scaffold(
            containerColor = Canvas,
            topBar = {
                CenterAlignedTopAppBar(
                    title = {
                        Column(horizontalAlignment = Alignment.CenterHorizontally) {
                            Text("ITR Computation", fontWeight = FontWeight.Bold)
                            Text(
                                "Income & tax liability",
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    },
                )
            },
        ) { innerPadding ->
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(innerPadding)
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 18.dp, vertical = 12.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp),
            ) {
                HeroCard()

                StepCard(number = "1", title = "Select your return JSON") {
                    Text(
                        "Use the original JSON downloaded from the Income Tax e-Filing portal.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    Spacer(Modifier.height(12.dp))
                    if (selectedName == null) {
                        OutlinedCard(
                            modifier = Modifier.fillMaxWidth(),
                            colors = CardDefaults.outlinedCardColors(containerColor = Canvas),
                        ) {
                            Column(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(18.dp),
                                horizontalAlignment = Alignment.CenterHorizontally,
                                verticalArrangement = Arrangement.spacedBy(10.dp),
                            ) {
                                Text(
                                    "JSON",
                                    color = Navy,
                                    fontWeight = FontWeight.ExtraBold,
                                    style = MaterialTheme.typography.titleLarge,
                                )
                                Text(
                                    "No file selected",
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                )
                                OutlinedButton(
                                    onClick = {
                                        filePicker.launch(
                                            arrayOf("application/json", "text/json", "*/*"),
                                        )
                                    },
                                ) {
                                    Text("Choose JSON file")
                                }
                            }
                        }
                    } else {
                        SelectedFileCard(
                            name = selectedName.orEmpty(),
                            details = inspectionDetails ?: "Checking return details…",
                            onChange = {
                                filePicker.launch(
                                    arrayOf("application/json", "text/json", "*/*"),
                                )
                            },
                        )
                    }
                }

                StepCard(number = "2", title = "Generate computation PDF") {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text("Secure server", fontWeight = FontWeight.SemiBold)
                            Text(
                                "Connected over HTTPS",
                                style = MaterialTheme.typography.bodySmall,
                                color = Success,
                            )
                        }
                        TextButton(onClick = { showAdvanced = !showAdvanced }) {
                            Text(if (showAdvanced) "Hide settings" else "Advanced")
                        }
                    }

                    if (showAdvanced) {
                        OutlinedTextField(
                            value = endpoint,
                            onValueChange = {
                                endpoint = it
                                preferences.edit().putString("api_url", it).apply()
                            },
                            modifier = Modifier.fillMaxWidth(),
                            label = { Text("API server") },
                            supportingText = {
                                Text("Change only when using a trusted private server.")
                            },
                            singleLine = true,
                        )
                        TextButton(
                            onClick = {
                                endpoint = BuildConfig.DEFAULT_API_BASE_URL
                                preferences.edit()
                                    .putString("api_url", BuildConfig.DEFAULT_API_BASE_URL)
                                    .apply()
                            },
                        ) {
                            Text("Restore production server")
                        }
                    }

                    Spacer(Modifier.height(4.dp))
                    Button(
                        onClick = {
                            val uri = selectedUri ?: return@Button
                            isLoading = true
                            generatedFile = null
                            generatedDetails = null
                            status = "Preparing your computation PDF…"
                            statusTone = StatusTone.INFO
                            scope.launch {
                                runCatching { PdfApi.generate(context, uri, endpoint) }
                                    .onSuccess { result ->
                                        generatedFile = result.file
                                        generatedDetails =
                                            "${result.form ?: "ITR"} • AY ${result.assessmentYear ?: "—"}"
                                        status = "Your computation PDF is ready."
                                        statusTone = StatusTone.SUCCESS
                                    }
                                    .onFailure {
                                        status = friendlyError(it)
                                        statusTone = StatusTone.ERROR
                                    }
                                isLoading = false
                            }
                        },
                        enabled = selectedUri != null && endpoint.isNotBlank() && !isLoading,
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(52.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = Navy,
                            disabledContainerColor = Navy.copy(alpha = 0.35f),
                        ),
                        shape = RoundedCornerShape(12.dp),
                    ) {
                        if (isLoading) {
                            CircularProgressIndicator(
                                modifier = Modifier.size(22.dp),
                                color = Color.White,
                                strokeWidth = 2.dp,
                            )
                            Text("  Generating…")
                        } else {
                            Text("Generate computation PDF", fontWeight = FontWeight.SemiBold)
                        }
                    }
                }

                StatusCard(message = status, tone = statusTone)

                generatedFile?.let { pdf ->
                    ResultCard(
                        details = generatedDetails.orEmpty(),
                        onOpen = { openPdf(pdf) },
                        onSave = { saveLauncher.launch(pdf.name) },
                        onShare = { sharePdf(pdf) },
                    )
                }

                PrivacyCard()
                Spacer(Modifier.height(12.dp))
            }
        }
    }

    @Composable
    private fun HeroCard() {
        Card(
            modifier = Modifier.fillMaxWidth(),
            colors = CardDefaults.cardColors(containerColor = Navy),
            shape = RoundedCornerShape(20.dp),
            elevation = CardDefaults.cardElevation(defaultElevation = 3.dp),
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(20.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(16.dp),
            ) {
                Box(
                    modifier = Modifier
                        .size(70.dp)
                        .clip(RoundedCornerShape(18.dp))
                        .background(NavySoft),
                    contentAlignment = Alignment.Center,
                ) {
                    Image(
                        painter = painterResource(R.mipmap.ic_launcher_foreground),
                        contentDescription = null,
                        modifier = Modifier.size(68.dp),
                    )
                }
                Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                    Text(
                        "Professional tax computation",
                        color = Color.White,
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.Bold,
                    )
                    Text(
                        "Convert an ITR-1, ITR-2, ITR-3 or ITR-4 JSON into a clear, CA-style PDF.",
                        color = Color.White.copy(alpha = 0.78f),
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }
            }
        }
    }

    @Composable
    private fun StepCard(
        number: String,
        title: String,
        content: @Composable ColumnScope.() -> Unit,
    ) {
        Card(
            modifier = Modifier.fillMaxWidth(),
            colors = CardDefaults.cardColors(containerColor = Color.White),
            shape = RoundedCornerShape(18.dp),
            elevation = CardDefaults.cardElevation(defaultElevation = 1.dp),
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(18.dp),
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                ) {
                    Box(
                        modifier = Modifier
                            .size(30.dp)
                            .clip(CircleShape)
                            .background(Saffron),
                        contentAlignment = Alignment.Center,
                    ) {
                        Text(number, color = Color.White, fontWeight = FontWeight.Bold)
                    }
                    Text(
                        title,
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                    )
                }
                Spacer(Modifier.height(14.dp))
                content()
            }
        }
    }

    @Composable
    private fun SelectedFileCard(name: String, details: String, onChange: () -> Unit) {
        OutlinedCard(
            modifier = Modifier.fillMaxWidth(),
            colors = CardDefaults.outlinedCardColors(containerColor = SuccessSurface),
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(14.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Box(
                    modifier = Modifier
                        .size(42.dp)
                        .clip(RoundedCornerShape(10.dp))
                        .background(Success),
                    contentAlignment = Alignment.Center,
                ) {
                    Text("JSON", color = Color.White, fontWeight = FontWeight.Bold)
                }
                Column(modifier = Modifier.weight(1f)) {
                    Text(
                        name,
                        fontWeight = FontWeight.SemiBold,
                        maxLines = 2,
                    )
                    Text(
                        details,
                        color = Success,
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
                TextButton(onClick = onChange) { Text("Change") }
            }
        }
    }

    @Composable
    private fun StatusCard(message: String, tone: StatusTone) {
        val background = when (tone) {
            StatusTone.SUCCESS -> SuccessSurface
            StatusTone.ERROR -> ErrorSurface
            StatusTone.INFO -> InfoSurface
        }
        val foreground = when (tone) {
            StatusTone.SUCCESS -> Success
            StatusTone.ERROR -> Error
            StatusTone.INFO -> NavySoft
        }
        val label = when (tone) {
            StatusTone.SUCCESS -> "Ready"
            StatusTone.ERROR -> "Needs attention"
            StatusTone.INFO -> "Status"
        }
        Card(
            modifier = Modifier.fillMaxWidth(),
            colors = CardDefaults.cardColors(containerColor = background),
            shape = RoundedCornerShape(14.dp),
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(15.dp),
                verticalArrangement = Arrangement.spacedBy(3.dp),
            ) {
                Text(
                    label.uppercase(),
                    color = foreground,
                    fontWeight = FontWeight.Bold,
                    style = MaterialTheme.typography.labelSmall,
                )
                Text(message, color = foreground, style = MaterialTheme.typography.bodyMedium)
            }
        }
    }

    @Composable
    private fun ResultCard(
        details: String,
        onOpen: () -> Unit,
        onSave: () -> Unit,
        onShare: () -> Unit,
    ) {
        Card(
            modifier = Modifier.fillMaxWidth(),
            colors = CardDefaults.cardColors(containerColor = Color.White),
            shape = RoundedCornerShape(18.dp),
            elevation = CardDefaults.cardElevation(defaultElevation = 2.dp),
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(18.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                ) {
                    Box(
                        modifier = Modifier
                            .size(46.dp)
                            .clip(CircleShape)
                            .background(SuccessSurface),
                        contentAlignment = Alignment.Center,
                    ) {
                        Text("✓", color = Success, fontWeight = FontWeight.Bold)
                    }
                    Column {
                        Text(
                            "Computation PDF ready",
                            fontWeight = FontWeight.Bold,
                            style = MaterialTheme.typography.titleMedium,
                        )
                        Text(
                            details,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.bodySmall,
                        )
                    }
                }
                HorizontalDivider(color = Canvas)
                Button(
                    onClick = onOpen,
                    modifier = Modifier.fillMaxWidth(),
                    colors = ButtonDefaults.buttonColors(containerColor = Navy),
                ) {
                    Text("Open PDF")
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    OutlinedButton(onClick = onSave, modifier = Modifier.weight(1f)) {
                        Text("Save as")
                    }
                    OutlinedButton(onClick = onShare, modifier = Modifier.weight(1f)) {
                        Text("Share")
                    }
                }
            }
        }
    }

    @Composable
    private fun PrivacyCard() {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 8.dp, vertical = 4.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(5.dp),
        ) {
            Text(
                "Privacy-first processing",
                color = Navy,
                fontWeight = FontWeight.SemiBold,
            )
            Text(
                "Your selected JSON is transmitted over HTTPS only to generate the PDF. " +
                    "The supplied service does not retain the uploaded file.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.bodySmall,
                textAlign = TextAlign.Center,
            )
            Text(
                "This software is an independent utility and is not affiliated with or endorsed by " +
                    "the Income Tax Department of India.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelSmall,
                textAlign = TextAlign.Center,
            )
        }
    }

    private fun friendlyError(error: Throwable): String {
        val message = error.message.orEmpty()
        return when {
            message.contains("timeout", ignoreCase = true) ->
                "The server is taking longer than expected. Wait a moment and try again."
            message.contains("Unable to resolve host", ignoreCase = true) ||
                message.contains("connect", ignoreCase = true) ->
                "Could not reach the secure server. Check your internet connection and try again."
            message.isNotBlank() -> message
            else -> "PDF generation failed. Please verify the JSON and try again."
        }
    }

    private fun displayName(uri: Uri): String {
        return contentResolver.query(
            uri,
            arrayOf(OpenableColumns.DISPLAY_NAME),
            null,
            null,
            null,
        )?.use { cursor ->
            if (cursor.moveToFirst()) {
                cursor.getString(cursor.getColumnIndexOrThrow(OpenableColumns.DISPLAY_NAME))
            } else {
                null
            }
        } ?: "return.json"
    }

    private fun pdfUri(file: File): Uri =
        FileProvider.getUriForFile(this, "$packageName.files", file)

    private fun openPdf(file: File) {
        val intent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(pdfUri(file), "application/pdf")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        try {
            startActivity(intent)
        } catch (_: ActivityNotFoundException) {
            startActivity(
                Intent.createChooser(
                    Intent(Intent.ACTION_SEND).apply {
                        type = "application/pdf"
                        putExtra(Intent.EXTRA_STREAM, pdfUri(file))
                        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    },
                    "Open PDF with",
                ),
            )
        }
    }

    private fun sharePdf(file: File) {
        startActivity(
            Intent.createChooser(
                Intent(Intent.ACTION_SEND).apply {
                    type = "application/pdf"
                    putExtra(Intent.EXTRA_STREAM, pdfUri(file))
                    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                },
                "Share computation PDF",
            ),
        )
    }
}
