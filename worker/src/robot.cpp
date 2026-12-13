#include <curl/curl.h>

#include <csignal>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <string>
#include <thread>
#include <chrono>

static volatile std::sig_atomic_t detener = 0;
static void manejar_senal(int) {
    detener = 1;
}

static size_t acumular(char *datos, size_t tam, size_t n, void *destino) {
    if (tam != 0 && n > std::numeric_limits<size_t>::max() / tam)
        return 0;
    auto *cuerpo = static_cast<std::string *>(destino);
    const size_t bytes = tam * n;
    if (bytes > 4096 || cuerpo->size() > 4096 - bytes)
        return 0;
    cuerpo->append(datos, bytes);
    return bytes;
}

static void ejecutar_ciclo(const std::string &backend, const std::string &token,
                           const std::string &ruta) {
    CURL *curl = curl_easy_init();
    if (!curl)
        return;
    const std::string url = backend + ruta;
    const std::string encabezado = "X-Internal-Token: " + token;
    curl_slist *encabezados = curl_slist_append(nullptr, encabezado.c_str());
    std::string respuesta;
    curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
    curl_easy_setopt(curl, CURLOPT_HTTPHEADER, encabezados);
    curl_easy_setopt(curl, CURLOPT_POST, 1L);
    curl_easy_setopt(curl, CURLOPT_POSTFIELDS, "");
    curl_easy_setopt(curl, CURLOPT_TIMEOUT, 30L);
    curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT, 5L);
    curl_easy_setopt(curl, CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, acumular);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, &respuesta);
    long codigo = 0;
    const CURLcode resultado = curl_easy_perform(curl);
    if (resultado == CURLE_OK)
        curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &codigo);
    // No se imprimen datos de usuarios ni respuestas remotas en el registro.
    std::cout << "[robot] Ciclo HTTP " << codigo << ", transporte " << resultado
              << std::endl;
    curl_slist_free_all(encabezados);
    curl_easy_cleanup(curl);
}

int main() {
    std::signal(SIGTERM, manejar_senal);
    std::signal(SIGINT, manejar_senal);
    const char *backend = std::getenv("BACKEND_URL");
    const char *token = std::getenv("WORKER_TOKEN");
    if (!backend || !token || !*token ||
        std::string(token).find_first_of("\r\n") != std::string::npos) {
        std::cerr << "[robot] Configuración incompleta." << std::endl;
        return 1;
    }
    const char *modo_env = std::getenv("WORKER_MODE");
    const std::string modo = modo_env ? modo_env : "aprobaciones";
    if (modo != "aprobaciones" && modo != "alertas")
        return 1;
    const std::string ruta =
        modo == "alertas" ? "/api/internal/monitoreo" : "/api/internal/ciclo";
    int intervalo = modo == "alertas" ? 1 : 60;
    if (const char *configurado = std::getenv("WORKER_INTERVAL_SECONDS")) {
        try {
            size_t fin = 0;
            intervalo = std::stoi(configurado, &fin);
            if (fin != std::string(configurado).size() || intervalo < 1 ||
                intervalo > 86400)
                return 1;
        } catch (...) {
            return 1;
        }
    }
    if (curl_global_init(CURL_GLOBAL_DEFAULT) != CURLE_OK)
        return 1;
    while (!detener) {
        ejecutar_ciclo(backend, token, ruta);
        for (int i = 0; i < intervalo && !detener; ++i)
            std::this_thread::sleep_for(std::chrono::seconds(1));
    }
    curl_global_cleanup();
    return 0;
}
