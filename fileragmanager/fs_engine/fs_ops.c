/*
 * FileRAGManager - High-performance filesystem operations
 * C extension for Python
 */

#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <dirent.h>
#include <unistd.h>
#include <errno.h>
#include <time.h>
#include <fcntl.h>
#include <limits.h>

#if PY_MAJOR_VERSION >= 3
#define IS_PY3K
#endif

/* Module state structure */
typedef struct {
    PyObject *error;
} module_state;

#ifdef IS_PY3K
#define GETSTATE(m) ((module_state*)PyModule_GetState(m))
#else
#define GETSTATE(m) (&_state)
static module_state _state;
#endif

/* Function declarations */
static PyObject* fast_scan_directory(PyObject *self, PyObject *args);
static PyObject* get_file_metadata(PyObject *self, PyObject *args);
static PyObject* calculate_file_hash(PyObject *self, PyObject *args);
static PyObject* safe_move_file(PyObject *self, PyObject *args);
static PyObject* safe_copy_file(PyObject *self, PyObject *args);

/* Method definitions */
static PyMethodDef FsOpsMethods[] = {
    {"fast_scan_directory", fast_scan_directory, METH_VARARGS, "Fast directory scanning"},
    {"get_file_metadata", get_file_metadata, METH_VARARGS, "Get file metadata"},
    {"calculate_file_hash", calculate_file_hash, METH_VARARGS, "Calculate file hash"},
    {"safe_move_file", safe_move_file, METH_VARARGS, "Safely move a file"},
    {"safe_copy_file", safe_copy_file, METH_VARARGS, "Safely copy a file"},
    {NULL, NULL, 0, NULL}
};

/* Module initialization */
#ifdef IS_PY3K
static int fs_ops_traverse(PyObject *m, visitproc visit, void *arg) {
    Py_VISIT(GETSTATE(m)->error);
    return 0;
}

static int fs_ops_clear(PyObject *m) {
    Py_CLEAR(GETSTATE(m)->error);
    return 0;
}

static struct PyModuleDef moduledef = {
    PyModuleDef_HEAD_INIT,
    "_fs_ops",
    NULL,
    sizeof(module_state),
    FsOpsMethods,
    NULL,
    fs_ops_traverse,
    fs_ops_clear,
    NULL
};

#define INITERROR return NULL

PyMODINIT_FUNC
PyInit__fs_ops(void)
#else
#define INITERROR return

void
init_fs_ops(void)
#endif
{
#ifdef IS_PY3K
    PyObject *module = PyModule_Create(&moduledef);
#else
    PyObject *module = Py_InitModule("_fs_ops", FsOpsMethods);
#endif

    if (module == NULL)
        INITERROR;

    module_state *st = GETSTATE(module);
    st->error = PyErr_NewException("_fs_ops.Error", NULL, NULL);
    if (st->error == NULL) {
        Py_DECREF(module);
        INITERROR;
    }

#ifdef IS_PY3K
    return module;
#endif
}

/* Helper function to get file type from extension */
static const char* get_file_type_from_extension(const char* filename) {
    const char* ext = strrchr(filename, '.');
    if (!ext) return "unknown";
    
    ext++; // Skip the dot
    
    // Code files
    if (strcmp(ext, "py") == 0 || strcmp(ext, "js") == 0 || strcmp(ext, "ts") == 0 ||
        strcmp(ext, "java") == 0 || strcmp(ext, "cpp") == 0 || strcmp(ext, "c") == 0 ||
        strcmp(ext, "h") == 0 || strcmp(ext, "hpp") == 0 || strcmp(ext, "cs") == 0 ||
        strcmp(ext, "php") == 0 || strcmp(ext, "rb") == 0 || strcmp(ext, "go") == 0 ||
        strcmp(ext, "rs") == 0 || strcmp(ext, "swift") == 0 || strcmp(ext, "kt") == 0 ||
        strcmp(ext, "html") == 0 || strcmp(ext, "css") == 0 || strcmp(ext, "scss") == 0 ||
        strcmp(ext, "sass") == 0 || strcmp(ext, "xml") == 0 || strcmp(ext, "json") == 0 ||
        strcmp(ext, "yaml") == 0 || strcmp(ext, "yml") == 0 || strcmp(ext, "toml") == 0 ||
        strcmp(ext, "ini") == 0 || strcmp(ext, "cfg") == 0 || strcmp(ext, "conf") == 0 ||
        strcmp(ext, "sh") == 0 || strcmp(ext, "bash") == 0 || strcmp(ext, "zsh") == 0 ||
        strcmp(ext, "fish") == 0 || strcmp(ext, "ps1") == 0 || strcmp(ext, "bat") == 0 ||
        strcmp(ext, "sql") == 0 || strcmp(ext, "r") == 0 || strcmp(ext, "m") == 0 ||
        strcmp(ext, "scala") == 0 || strcmp(ext, "clj") == 0 || strcmp(ext, "hs") == 0 ||
        strcmp(ext, "ml") == 0) {
        return "code";
    }
    
    // Document files
    if (strcmp(ext, "pdf") == 0 || strcmp(ext, "doc") == 0 || strcmp(ext, "docx") == 0 ||
        strcmp(ext, "txt") == 0 || strcmp(ext, "rtf") == 0 || strcmp(ext, "odt") == 0 ||
        strcmp(ext, "md") == 0 || strcmp(ext, "tex") == 0 || strcmp(ext, "epub") == 0 ||
        strcmp(ext, "mobi") == 0 || strcmp(ext, "pages") == 0) {
        return "document";
    }
    
    // Image files
    if (strcmp(ext, "jpg") == 0 || strcmp(ext, "jpeg") == 0 || strcmp(ext, "png") == 0 ||
        strcmp(ext, "gif") == 0 || strcmp(ext, "bmp") == 0 || strcmp(ext, "tiff") == 0 ||
        strcmp(ext, "svg") == 0 || strcmp(ext, "webp") == 0 || strcmp(ext, "ico") == 0 ||
        strcmp(ext, "raw") == 0 || strcmp(ext, "heic") == 0) {
        return "image";
    }
    
    // Video files
    if (strcmp(ext, "mp4") == 0 || strcmp(ext, "avi") == 0 || strcmp(ext, "mov") == 0 ||
        strcmp(ext, "wmv") == 0 || strcmp(ext, "flv") == 0 || strcmp(ext, "webm") == 0 ||
        strcmp(ext, "mkv") == 0 || strcmp(ext, "m4v") == 0 || strcmp(ext, "3gp") == 0 ||
        strcmp(ext, "ogv") == 0) {
        return "video";
    }
    
    // Audio files
    if (strcmp(ext, "mp3") == 0 || strcmp(ext, "wav") == 0 || strcmp(ext, "flac") == 0 ||
        strcmp(ext, "aac") == 0 || strcmp(ext, "ogg") == 0 || strcmp(ext, "wma") == 0 ||
        strcmp(ext, "m4a") == 0 || strcmp(ext, "opus") == 0 || strcmp(ext, "aiff") == 0) {
        return "audio";
    }
    
    // Archive files
    if (strcmp(ext, "zip") == 0 || strcmp(ext, "rar") == 0 || strcmp(ext, "7z") == 0 ||
        strcmp(ext, "tar") == 0 || strcmp(ext, "gz") == 0 || strcmp(ext, "bz2") == 0 ||
        strcmp(ext, "xz") == 0 || strcmp(ext, "lzma") == 0 || strcmp(ext, "dmg") == 0 ||
        strcmp(ext, "iso") == 0) {
        return "archive";
    }
    
    // Data files
    if (strcmp(ext, "csv") == 0 || strcmp(ext, "xlsx") == 0 || strcmp(ext, "xls") == 0 ||
        strcmp(ext, "db") == 0 || strcmp(ext, "sqlite") == 0) {
        return "data";
    }
    
    // Config files
    if (strcmp(ext, "config") == 0 || strcmp(ext, "ini") == 0 || strcmp(ext, "cfg") == 0 ||
        strcmp(ext, "conf") == 0 || strcmp(ext, "properties") == 0 || strcmp(ext, "env") == 0 ||
        strcmp(ext, "rc") == 0) {
        return "config";
    }
    
    // Temporary files
    if (strcmp(ext, "tmp") == 0 || strcmp(ext, "temp") == 0 || strcmp(ext, "swp") == 0 ||
        strcmp(ext, "swo") == 0 || strcmp(ext, "bak") == 0 || strcmp(ext, "backup") == 0 ||
        strcmp(ext, "log") == 0 || strcmp(ext, "cache") == 0 || strcmp(ext, "lock") == 0) {
        return "temporary";
    }
    
    return "unknown";
}

/* Fast directory scanning function */
static PyObject* fast_scan_directory(PyObject *self, PyObject *args) {
    const char* dir_path;
    int max_files = 10000;
    
    if (!PyArg_ParseTuple(args, "s|i", &dir_path, &max_files)) {
        return NULL;
    }
    
    DIR* dir = opendir(dir_path);
    if (!dir) {
        PyErr_SetFromErrno(PyExc_OSError);
        return NULL;
    }
    
    PyObject* file_list = PyList_New(0);
    struct dirent* entry;
    int file_count = 0;
    
    while ((entry = readdir(dir)) != NULL && file_count < max_files) {
        // Skip . and ..
        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        
        // Build full path
        char full_path[PATH_MAX];
        snprintf(full_path, PATH_MAX, "%s/%s", dir_path, entry->d_name);
        
        struct stat st;
        if (stat(full_path, &st) == -1) {
            continue; // Skip files we can't stat
        }
        
        // Only process regular files
        if (!S_ISREG(st.st_mode)) {
            continue;
        }
        
        // Create file info dictionary
        PyObject* file_info = PyDict_New();
        
        // File path
        PyDict_SetItemString(file_info, "path", PyUnicode_FromString(full_path));
        
        // File name
        PyDict_SetItemString(file_info, "name", PyUnicode_FromString(entry->d_name));
        
        // File size
        PyDict_SetItemString(file_info, "size", PyLong_FromLongLong(st.st_size));
        
        // File type
        const char* file_type = get_file_type_from_extension(entry->d_name);
        PyDict_SetItemString(file_info, "file_type", PyUnicode_FromString(file_type));
        
        // Extension
        const char* ext = strrchr(entry->d_name, '.');
        if (ext) {
            PyDict_SetItemString(file_info, "extension", PyUnicode_FromString(ext));
        } else {
            PyDict_SetItemString(file_info, "extension", PyUnicode_FromString(""));
        }
        
        // Timestamps
        PyDict_SetItemString(file_info, "created_time", PyLong_FromLong(st.st_ctime));
        PyDict_SetItemString(file_info, "modified_time", PyLong_FromLong(st.st_mtime));
        PyDict_SetItemString(file_info, "accessed_time", PyLong_FromLong(st.st_atime));
        
        // Add to list
        PyList_Append(file_list, file_info);
        Py_DECREF(file_info);
        
        file_count++;
    }
    
    closedir(dir);
    return file_list;
}

/* Get file metadata function */
static PyObject* get_file_metadata(PyObject *self, PyObject *args) {
    const char* file_path;
    
    if (!PyArg_ParseTuple(args, "s", &file_path)) {
        return NULL;
    }
    
    struct stat st;
    if (stat(file_path, &st) == -1) {
        PyErr_SetFromErrno(PyExc_OSError);
        return NULL;
    }
    
    PyObject* metadata = PyDict_New();
    
    // Basic info
    PyDict_SetItemString(metadata, "size", PyLong_FromLongLong(st.st_size));
    PyDict_SetItemString(metadata, "mode", PyLong_FromLong(st.st_mode));
    PyDict_SetItemString(metadata, "uid", PyLong_FromLong(st.st_uid));
    PyDict_SetItemString(metadata, "gid", PyLong_FromLong(st.st_gid));
    
    // Timestamps
    PyDict_SetItemString(metadata, "created_time", PyLong_FromLong(st.st_ctime));
    PyDict_SetItemString(metadata, "modified_time", PyLong_FromLong(st.st_mtime));
    PyDict_SetItemString(metadata, "accessed_time", PyLong_FromLong(st.st_atime));
    
    // File type
    const char* filename = strrchr(file_path, '/');
    if (filename) {
        filename++; // Skip the slash
    } else {
        filename = file_path;
    }
    
    const char* file_type = get_file_type_from_extension(filename);
    PyDict_SetItemString(metadata, "file_type", PyUnicode_FromString(file_type));
    
    return metadata;
}

/* Calculate file hash function (simplified) */
static PyObject* calculate_file_hash(PyObject *self, PyObject *args) {
    const char* file_path;
    
    if (!PyArg_ParseTuple(args, "s", &file_path)) {
        return NULL;
    }
    
    FILE* file = fopen(file_path, "rb");
    if (!file) {
        PyErr_SetFromErrno(PyExc_OSError);
        return NULL;
    }
    
    // Simple hash calculation (for demonstration)
    unsigned long hash = 5381;
    int c;
    
    while ((c = fgetc(file)) != EOF) {
        hash = ((hash << 5) + hash) + c; // hash * 33 + c
    }
    
    fclose(file);
    
    char hash_str[32];
    snprintf(hash_str, sizeof(hash_str), "%lu", hash);
    
    return PyUnicode_FromString(hash_str);
}

/* Safe move file function */
static PyObject* safe_move_file(PyObject *self, PyObject *args) {
    const char* source_path;
    const char* target_path;
    
    if (!PyArg_ParseTuple(args, "ss", &source_path, &target_path)) {
        return NULL;
    }
    
    // Check if source exists
    if (access(source_path, F_OK) == -1) {
        PyErr_SetString(PyExc_FileNotFoundError, "Source file does not exist");
        return NULL;
    }
    
    // Create target directory if it doesn't exist
    char* target_dir = strdup(target_path);
    char* last_slash = strrchr(target_dir, '/');
    if (last_slash) {
        *last_slash = '\0';
        if (strlen(target_dir) > 0) {
            mkdir(target_dir, 0755);
        }
    }
    free(target_dir);
    
    // Move the file
    if (rename(source_path, target_path) == -1) {
        PyErr_SetFromErrno(PyExc_OSError);
        return NULL;
    }
    
    Py_RETURN_TRUE;
}

/* Safe copy file function */
static PyObject* safe_copy_file(PyObject *self, PyObject *args) {
    const char* source_path;
    const char* target_path;
    
    if (!PyArg_ParseTuple(args, "ss", &source_path, &target_path)) {
        return NULL;
    }
    
    // Check if source exists
    if (access(source_path, F_OK) == -1) {
        PyErr_SetString(PyExc_FileNotFoundError, "Source file does not exist");
        return NULL;
    }
    
    // Create target directory if it doesn't exist
    char* target_dir = strdup(target_path);
    char* last_slash = strrchr(target_dir, '/');
    if (last_slash) {
        *last_slash = '\0';
        if (strlen(target_dir) > 0) {
            mkdir(target_dir, 0755);
        }
    }
    free(target_dir);
    
    // Copy the file
    FILE* source = fopen(source_path, "rb");
    if (!source) {
        PyErr_SetFromErrno(PyExc_OSError);
        return NULL;
    }
    
    FILE* target = fopen(target_path, "wb");
    if (!target) {
        fclose(source);
        PyErr_SetFromErrno(PyExc_OSError);
        return NULL;
    }
    
    char buffer[4096];
    size_t bytes_read;
    while ((bytes_read = fread(buffer, 1, sizeof(buffer), source)) > 0) {
        if (fwrite(buffer, 1, bytes_read, target) != bytes_read) {
            fclose(source);
            fclose(target);
            unlink(target_path); // Remove partial file
            PyErr_SetFromErrno(PyExc_OSError);
            return NULL;
        }
    }
    
    fclose(source);
    fclose(target);
    
    Py_RETURN_TRUE;
}
