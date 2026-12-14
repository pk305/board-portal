package ke.co.acentria.boardportal.feature.papers

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Color as AndroidColor
import android.graphics.pdf.PdfRenderer
import android.os.ParcelFileDescriptor
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.unit.dp
import androidx.core.graphics.createBitmap
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.navigation.NavGraphBuilder
import androidx.navigation.compose.composable
import androidx.navigation.toRoute
import dagger.hilt.android.lifecycle.HiltViewModel
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable
import ke.co.acentria.boardportal.core.common.AppError
import ke.co.acentria.boardportal.core.common.LoadState
import ke.co.acentria.boardportal.core.common.Outcome
import ke.co.acentria.boardportal.core.data.PaperRepository
import ke.co.acentria.boardportal.core.designsystem.LoadStateContent
import ke.co.acentria.boardportal.core.model.DocumentId
import java.io.File
import java.util.UUID
import javax.inject.Inject

@Serializable data class PaperRoute(val id: String)

fun NavGraphBuilder.paperScreen(onClose: () -> Unit) {
    composable<PaperRoute> { PaperViewerScreen(onClose) }
}

data class PageImage(val index: Int, val count: Int, val bitmap: Bitmap)

/**
 * View-only paper reader (M04; ISO/IEC 27001 A.5.14, A.8.12).
 *
 * - The file is the API's per-user watermarked copy, fetched through a two-minute link.
 * - Android's PdfRenderer needs a seekable file, so the PDF is written to a private
 *   no-backup folder for as long as the viewer is open and deleted when it closes; any
 *   leftovers are deleted at app start ([PaperFiles.purge]). Nothing is cached between views.
 * - No share, print, copy or "open with" action exists. Screenshots are blocked app-wide.
 * - Non-PDF papers are not shown in the app until the API watermarks them (open decision Q9).
 */
@HiltViewModel
class PaperViewModel @Inject constructor(
    savedState: SavedStateHandle,
    private val repo: PaperRepository,
    private val files: PaperFiles,
) : ViewModel() {
    private val id = DocumentId(savedState.toRoute<PaperRoute>().id)
    private val state = MutableStateFlow<LoadState<PageImage>>(LoadState.Loading)
    val ui: StateFlow<LoadState<PageImage>> = state.asStateFlow()

    private var file: File? = null
    private var descriptor: ParcelFileDescriptor? = null
    private var renderer: PdfRenderer? = null

    init { load() }

    fun load() {
        state.value = LoadState.Loading
        viewModelScope.launch {
            when (val result = repo.fetch(id)) {
                is Outcome.Failure -> state.value = LoadState.Failed(result.error)
                is Outcome.Success -> if (!result.value.isPdf) {
                    state.value = LoadState.Failed(AppError.Rejected("This paper can't be opened in the app yet. Open it in the portal on a computer."))
                } else {
                    withContext(Dispatchers.IO) { open(result.value.bytes) }
                    show(0)
                }
            }
        }
    }

    fun show(index: Int) {
        val r = renderer ?: return
        if (index !in 0 until r.pageCount) return
        viewModelScope.launch {
            val bitmap = withContext(Dispatchers.Default) {
                r.openPage(index).use { page ->
                    createBitmap(page.width * 2, page.height * 2).also {
                        it.eraseColor(AndroidColor.WHITE)
                        page.render(it, null, null, PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY)
                    }
                }
            }
            state.value = LoadState.Loaded(PageImage(index, r.pageCount, bitmap))
        }
    }

    private fun open(bytes: ByteArray) {
        val f = files.newFile().apply { writeBytes(bytes) }
        val fd = ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_ONLY)
        file = f
        descriptor = fd
        renderer = PdfRenderer(fd)
    }

    override fun onCleared() {
        renderer?.close()
        descriptor?.close()
        file?.delete()
    }
}

@javax.inject.Singleton
class PaperFiles @Inject constructor(@ApplicationContext private val context: Context) {
    private val dir: File get() = File(context.noBackupFilesDir, "papers").apply { mkdirs() }
    fun newFile(): File = File(dir, "${UUID.randomUUID()}.pdf")
    /** Called from Application.onCreate: removes anything a crash left behind. */
    fun purge() { dir.listFiles()?.forEach { it.delete() } }
}

@Composable
fun PaperViewerScreen(onClose: () -> Unit, vm: PaperViewModel = hiltViewModel()) {
    val ui by vm.ui.collectAsStateWithLifecycle()
    Column(Modifier.fillMaxSize().background(Color(0xFF141414))) {
        Text("Watermarked for you. Download off. Screenshots blocked.", color = Color(0xFFCFCFCF),
            style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(16.dp))
        Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.Center) {
            LoadStateContent(ui, vm::load) { page ->
                Image(page.bitmap.asImageBitmap(), contentDescription = "Page ${page.index + 1} of ${page.count}",
                    modifier = Modifier.padding(16.dp).fillMaxWidth())
            }
        }
        val page = when (val s = ui) { is LoadState.Loaded -> s.value; else -> null }
        Row(Modifier.padding(16.dp), horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
            OutlinedButton(onClick = { page?.let { vm.show(it.index - 1) } }, enabled = (page?.index ?: 0) > 0) { Text("Previous", color = Color.White) }
            OutlinedButton(onClick = { page?.let { vm.show(it.index + 1) } }, enabled = page != null && page.index < page.count - 1) { Text("Next", color = Color.White) }
            Box(Modifier.weight(1f), contentAlignment = Alignment.CenterEnd) {
                OutlinedButton(onClick = onClose) { Text("Done", color = Color.White) }
            }
        }
    }
}
