package com.veio.companion

import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.veio.companion.data.EndpointValidator
import com.veio.companion.data.TokenVault
import com.veio.companion.data.VeioApiClient
import com.veio.companion.model.ChatMessage
import com.veio.companion.model.DevicePermissions
import com.veio.companion.model.PcStatus
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

private val Night = Color(0xFF07111F)
private val Panel = Color(0xFF111F31)
private val PanelRaised = Color(0xFF182A40)
private val Cyan = Color(0xFF42D9F5)
private val Muted = Color(0xFF9BAFC3)
private val Good = Color(0xFF5FE0B2)
private val Danger = Color(0xFFFF8D9A)
private val VeioDarkScheme = darkColorScheme(
    primary = Cyan,
    secondary = Good,
    background = Night,
    surface = Panel,
    onPrimary = Night,
    onSecondary = Night,
    onBackground = Color.White,
    onSurface = Color.White
)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme(colorScheme = VeioDarkScheme) {
                Surface(modifier = Modifier.fillMaxSize(), color = Night) {
                    VeioCompanionApp()
                }
            }
        }
    }
}

@Composable
private fun VeioCompanionApp() {
    val context = LocalContext.current
    val preferences = remember {
        context.getSharedPreferences("veio_companion_settings", Context.MODE_PRIVATE)
    }
    val api = remember { VeioApiClient() }
    val scope = rememberCoroutineScope()

    var serverUrl by remember { mutableStateOf(preferences.getString("server_url", "") ?: "") }
    var pairingCode by remember { mutableStateOf("") }
    var deviceName by remember { mutableStateOf("VEIO Android") }
    var token by remember { mutableStateOf(TokenVault.read(context).orEmpty()) }
    var deviceId by remember { mutableStateOf(preferences.getString("device_id", "").orEmpty()) }
    var permissions by remember { mutableStateOf(DevicePermissions(deviceId, emptySet())) }
    var pcStatus by remember { mutableStateOf(PcStatus(false, false, false)) }
    val messages = remember { mutableStateListOf<ChatMessage>() }
    var messageText by remember { mutableStateOf("") }
    var selectedTab by remember { mutableIntStateOf(0) }
    var busy by remember { mutableStateOf(false) }
    var statusText by remember { mutableStateOf("") }
    var statusError by remember { mutableStateOf(false) }

    LaunchedEffect(serverUrl) {
        preferences.edit().putString("server_url", serverUrl).apply()
    }

    fun showStatus(message: String, error: Boolean = false) {
        statusText = message
        statusError = error
    }

    suspend fun refreshConnected() {
        val snapshot = withContext(Dispatchers.IO) {
            Triple(
                api.permissions(serverUrl, token),
                api.history(serverUrl, token),
                api.pcStatus(serverUrl, token)
            )
        }
        permissions = snapshot.first
        deviceId = snapshot.first.deviceId.ifBlank { deviceId }
        pcStatus = snapshot.third
        messages.clear()
        messages.addAll(snapshot.second)
        preferences.edit().putString("device_id", deviceId).apply()
    }

    fun launchTask(block: suspend () -> Unit) {
        scope.launch {
            busy = true
            statusText = ""
            statusError = false
            try {
                block()
            } catch (error: Exception) {
                showStatus(error.message ?: "حدث خطأ غير متوقع.", true)
            } finally {
                busy = false
            }
        }
    }

    LaunchedEffect(token, serverUrl) {
        if (token.isNotBlank() && serverUrl.isNotBlank()) {
            try {
                refreshConnected()
            } catch (error: Exception) {
                showStatus(error.message ?: "تعذر تحديث الاتصال.", true)
            }
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Night)
            .padding(horizontal = 18.dp, vertical = 14.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Surface(modifier = Modifier.size(46.dp), shape = CircleShape, color = PanelRaised) {
                Text(
                    "V",
                    color = Cyan,
                    fontSize = 25.sp,
                    fontWeight = FontWeight.Bold,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.padding(top = 5.dp)
                )
            }
            Column(modifier = Modifier.weight(1f)) {
                Text("VEIO", color = Color.White, fontSize = 23.sp, fontWeight = FontWeight.Bold)
                Text("LUNA companion", color = Muted, fontSize = 12.sp)
            }
            Surface(shape = RoundedCornerShape(50), color = Panel) {
                Text(
                    if (token.isBlank()) "غير مربوط" else "جهاز مرتبط",
                    color = if (token.isBlank()) Muted else Good,
                    fontSize = 11.sp,
                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 7.dp)
                )
            }
        }
        Spacer(Modifier.height(18.dp))

        if (token.isBlank()) {
            PairingPanel(
                serverUrl = serverUrl,
                onServerUrl = { serverUrl = it },
                pairingCode = pairingCode,
                onPairingCode = { pairingCode = it },
                deviceName = deviceName,
                onDeviceName = { deviceName = it },
                busy = busy,
                onPair = {
                    launchTask {
                        val normalized = EndpointValidator.normalize(serverUrl)
                        require(pairingCode.isNotBlank()) { "اكتب كود الاقتران الذي أنشأه VEIO على الكمبيوتر." }
                        val result = withContext(Dispatchers.IO) {
                            api.pair(normalized, pairingCode, deviceName)
                        }
                        TokenVault.save(context, result.token)
                        token = result.token
                        serverUrl = normalized
                        deviceId = result.deviceId
                        pairingCode = ""
                        preferences.edit().putString("device_id", deviceId).apply()
                        showStatus("تم ربط الهاتف بخادم VEIO.")
                    }
                }
            )
        } else {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TabButton("المحادثة", selectedTab == 0) { selectedTab = 0 }
                TabButton("الكمبيوتر", selectedTab == 1) { selectedTab = 1 }
                Spacer(Modifier.weight(1f))
                TextButton(
                    enabled = !busy,
                    onClick = { launchTask { refreshConnected(); showStatus("تم تحديث حالة الجهاز.") } }
                ) {
                    Text("تحديث", color = Cyan)
                }
            }
            Spacer(Modifier.height(12.dp))
            DeviceSummary(deviceId = deviceId, scopes = permissions.scopes, pcStatus = pcStatus)
            Spacer(Modifier.height(12.dp))
            if (selectedTab == 0) {
                ChatPanel(
                    messages = messages,
                    messageText = messageText,
                    onMessageText = { messageText = it },
                    busy = busy,
                    onSend = {
                        val outgoing = messageText.trim()
                        if (outgoing.isNotBlank()) {
                            launchTask {
                                messages.add(ChatMessage("user", outgoing))
                                messageText = ""
                                val reply = withContext(Dispatchers.IO) {
                                    api.sendChat(serverUrl, token, outgoing)
                                }
                                messages.add(ChatMessage("assistant", reply))
                            }
                        }
                    },
                    modifier = Modifier.weight(1f)
                )
            } else {
                PcPanel(
                    status = pcStatus,
                    scopes = permissions.scopes,
                    busy = busy,
                    onAction = { action ->
                        launchTask {
                            val reply = withContext(Dispatchers.IO) {
                                api.pcAction(serverUrl, token, action)
                            }
                            showStatus(reply)
                            pcStatus = withContext(Dispatchers.IO) { api.pcStatus(serverUrl, token) }
                        }
                    },
                    modifier = Modifier.weight(1f)
                )
            }
            Spacer(Modifier.height(10.dp))
            TextButton(
                enabled = !busy,
                onClick = {
                    launchTask {
                        var serverRevoked = false
                        try {
                            withContext(Dispatchers.IO) { api.unpair(serverUrl, token) }
                            serverRevoked = true
                        } catch (_: Exception) {
                            // Local credential removal must remain possible if the
                            // server token has already been revoked or the server is offline.
                        } finally {
                            TokenVault.clear(context)
                            token = ""
                            deviceId = ""
                            permissions = DevicePermissions("", emptySet())
                            messages.clear()
                            pcStatus = PcStatus(false, false, false)
                        }
                        if (serverRevoked) {
                            showStatus("تم فصل هذا الجهاز وإلغاء توكنه من VEIO.")
                        } else {
                            showStatus("تم حذف التوكن محلياً. تعذر تأكيد الإلغاء من الخادم؛ افصل الجهاز من VEIO على الكمبيوتر أيضاً.", true)
                        }
                    }
                }
            ) {
                Text("فصل هذا الجهاز", color = Danger)
            }
        }

        if (busy) {
            Row(
                modifier = Modifier.fillMaxWidth().padding(top = 12.dp),
                horizontalArrangement = Arrangement.Center
            ) {
                CircularProgressIndicator(color = Cyan, modifier = Modifier.size(22.dp), strokeWidth = 2.dp)
            }
        }
        if (statusText.isNotBlank()) {
            Spacer(Modifier.height(8.dp))
            Surface(
                color = if (statusError) Color(0xFF3B1D2B) else PanelRaised,
                shape = RoundedCornerShape(14.dp)
            ) {
                Text(
                    statusText,
                    color = if (statusError) Danger else Color.White,
                    fontSize = 12.sp,
                    modifier = Modifier.fillMaxWidth().padding(12.dp)
                )
            }
        }
        Spacer(Modifier.height(6.dp))
        Text(
            "اتصال HTTPS فقط • الصلاحيات تُدار من VEIO على الكمبيوتر",
            color = Muted,
            fontSize = 10.sp,
            textAlign = TextAlign.Center,
            modifier = Modifier.fillMaxWidth()
        )
    }
}

@Composable
private fun PairingPanel(
    serverUrl: String,
    onServerUrl: (String) -> Unit,
    pairingCode: String,
    onPairingCode: (String) -> Unit,
    deviceName: String,
    onDeviceName: (String) -> Unit,
    busy: Boolean,
    onPair: () -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Card(colors = CardDefaults.cardColors(containerColor = Panel)) {
            Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("اربط LUNA بهاتفك", color = Color.White, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                Text(
                    "أنشئ كود الاقتران من VEIO على الكمبيوتر، ثم أدخل عنوان الخادم والكود هنا.",
                    color = Muted,
                    fontSize = 13.sp
                )
            }
        }
        OutlinedTextField(
            value = serverUrl,
            onValueChange = onServerUrl,
            label = { Text("عنوان خادم VEIO (HTTPS)") },
            placeholder = { Text("https://veio-device.example.com:8765") },
            singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri),
            modifier = Modifier.fillMaxWidth()
        )
        OutlinedTextField(
            value = pairingCode,
            onValueChange = onPairingCode,
            label = { Text("كود الاقتران") },
            singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Ascii),
            modifier = Modifier.fillMaxWidth()
        )
        OutlinedTextField(
            value = deviceName,
            onValueChange = onDeviceName,
            label = { Text("اسم هذا الهاتف") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth()
        )
        Button(
            onClick = onPair,
            enabled = !busy && serverUrl.isNotBlank() && pairingCode.isNotBlank(),
            modifier = Modifier.fillMaxWidth(),
            colors = ButtonDefaults.buttonColors(containerColor = Cyan, contentColor = Night)
        ) {
            Text("اقتران آمن", fontWeight = FontWeight.Bold)
        }
        Text(
            "لا يقبل التطبيق HTTP غير المشفر أو الشهادات غير الموثوقة. لا تضع كلمة مرور أو مفتاحًا سريًا داخل عنوان الخادم.",
            color = Muted,
            fontSize = 11.sp
        )
    }
}

@Composable
private fun DeviceSummary(deviceId: String, scopes: Set<String>, pcStatus: PcStatus) {
    Card(colors = CardDefaults.cardColors(containerColor = Panel)) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("الجهاز المرتبط", color = Color.White, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
                Text(deviceId.ifBlank { "—" }, color = Cyan, fontSize = 11.sp)
            }
            Text("الصلاحيات الممنوحة", color = Muted, fontSize = 11.sp)
            val labels = scopes.sorted().joinToString("  •  ") { scopeLabel(it) }.ifBlank { "لا توجد صلاحيات" }
            Text(labels, color = Color.White, fontSize = 12.sp)
            HorizontalDivider(color = Color(0xFF2A3E55))
            Text(
                when {
                    pcStatus.enabled -> "التحكم بالكمبيوتر متاح لهذا الهاتف"
                    !pcStatus.globalEnabled -> "مفتاح التحكم العام متوقف على الكمبيوتر"
                    !pcStatus.deviceAllowed -> "هذا الهاتف لا يملك صلاحية pc:control"
                    else -> "التحكم غير متاح"
                },
                color = if (pcStatus.enabled) Good else Muted,
                fontSize = 11.sp
            )
        }
    }
}

@Composable
private fun ChatPanel(
    messages: List<ChatMessage>,
    messageText: String,
    onMessageText: (String) -> Unit,
    busy: Boolean,
    onSend: () -> Unit,
    modifier: Modifier = Modifier
) {
    Column(modifier = modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        LazyColumn(
            modifier = Modifier.weight(1f).fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            if (messages.isEmpty()) {
                item {
                    Text(
                        "ابدأ محادثتك مع LUNA. ستظهر رسائلك وردودها هنا.",
                        color = Muted,
                        fontSize = 13.sp,
                        modifier = Modifier.fillMaxWidth().padding(vertical = 30.dp),
                        textAlign = TextAlign.Center
                    )
                }
            }
            items(messages) { message -> MessageBubble(message) }
        }
        Row(verticalAlignment = Alignment.Bottom, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(
                value = messageText,
                onValueChange = onMessageText,
                placeholder = { Text("اكتب إلى LUNA...") },
                modifier = Modifier.weight(1f),
                maxLines = 4
            )
            Button(
                onClick = onSend,
                enabled = !busy && messageText.isNotBlank(),
                colors = ButtonDefaults.buttonColors(containerColor = Cyan, contentColor = Night)
            ) {
                Text("إرسال")
            }
        }
    }
}

@Composable
private fun MessageBubble(message: ChatMessage) {
    val isUser = message.role == "user"
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = if (isUser) Arrangement.End else Arrangement.Start
    ) {
        Surface(
            color = if (isUser) PanelRaised else Panel,
            shape = RoundedCornerShape(
                topStart = 16.dp,
                topEnd = 16.dp,
                bottomStart = if (isUser) 16.dp else 4.dp,
                bottomEnd = if (isUser) 4.dp else 16.dp
            ),
            modifier = Modifier.fillMaxWidth(0.88f)
        ) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                Text(
                    if (isUser) "أنت" else "LUNA",
                    color = if (isUser) Cyan else Good,
                    fontSize = 10.sp,
                    fontWeight = FontWeight.Bold
                )
                Text(message.content, color = Color.White, fontSize = 13.sp)
            }
        }
    }
}

@Composable
private fun PcPanel(
    status: PcStatus,
    scopes: Set<String>,
    busy: Boolean,
    onAction: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    Column(modifier = modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Card(colors = CardDefaults.cardColors(containerColor = Panel)) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                Text("تحكم الكمبيوتر", color = Color.White, fontSize = 19.sp, fontWeight = FontWeight.Bold)
                Text(
                    if (status.enabled) "متصل وجاهز للأوامر السريعة." else "التحكم غير مفعّل لهذا الهاتف.",
                    color = if (status.enabled) Good else Muted,
                    fontSize = 12.sp
                )
                if (!status.globalEnabled || !status.deviceAllowed || "pc:control" !in scopes) {
                    Text(
                        if (!status.globalEnabled) "فعّل التحكم العام من VEIO على الكمبيوتر أولاً."
                        else "امنح هذا الهاتف صلاحية pc:control من VEIO على الكمبيوتر.",
                        color = Muted,
                        fontSize = 11.sp
                    )
                }
            }
        }
        val enabled = status.enabled && "pc:control" in scopes && !busy
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            PcActionButton("قفل الشاشة", "lock", enabled, onAction, Modifier.weight(1f))
            PcActionButton("رفع الصوت", "volume_up", enabled, onAction, Modifier.weight(1f))
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            PcActionButton("خفض الصوت", "volume_down", enabled, onAction, Modifier.weight(1f))
            PcActionButton("كتم الصوت", "mute", enabled, onAction, Modifier.weight(1f))
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            PcActionButton("تشغيل / إيقاف", "play_pause", enabled, onAction, Modifier.weight(1f))
            PcActionButton("التالي", "next", enabled, onAction, Modifier.weight(1f))
        }
        Text(
            "الأوامر الخطيرة مثل إيقاف التشغيل وإعادة التشغيل غير موجودة في هذه الواجهة السريعة؛ تظل خاضعة لتأكيد مستقل.",
            color = Muted,
            fontSize = 11.sp
        )
    }
}

@Composable
private fun PcActionButton(
    label: String,
    action: String,
    enabled: Boolean,
    onAction: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    Button(
        onClick = { onAction(action) },
        enabled = enabled,
        modifier = modifier,
        colors = ButtonDefaults.buttonColors(containerColor = PanelRaised, contentColor = Color.White)
    ) {
        Text(label, fontSize = 11.sp, textAlign = TextAlign.Center)
    }
}

@Composable
private fun TabButton(label: String, selected: Boolean, onClick: () -> Unit) {
    Button(
        onClick = onClick,
        colors = ButtonDefaults.buttonColors(
            containerColor = if (selected) Cyan else Panel,
            contentColor = if (selected) Night else Color.White
        ),
        shape = RoundedCornerShape(50)
    ) {
        Text(label, fontSize = 12.sp)
    }
}

private fun scopeLabel(scope: String): String = when (scope) {
    "chat" -> "المحادثة"
    "history" -> "سجل المحادثة"
    "memory:read" -> "قراءة الذاكرة"
    "memory:write" -> "تعديل الذاكرة"
    "pc:control" -> "التحكم بالكمبيوتر"
    else -> scope
}
