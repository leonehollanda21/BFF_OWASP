package com.synpase_energy.bff_syneng;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;

import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class BffSynEngApplicationTests {

    @LocalServerPort
    int port;

    @Test
    void contextLoads() {
    }

    @Test
    void openApiDocsEndpointShouldBeAvailable() throws Exception {
        // springdoc expõe o JSON da especificação em /v3/api-docs
        URL url = new URL("http://localhost:" + port + "/v3/api-docs");
        HttpURLConnection conn = (HttpURLConnection) url.openConnection();
        conn.setRequestMethod("GET");
        conn.setConnectTimeout(3000);
        // A geração do /v3/api-docs pode levar alguns segundos (especialmente em primeira carga).
        conn.setReadTimeout(15000);

        assertThat(conn.getResponseCode()).isEqualTo(200);

        try (InputStream in = conn.getInputStream()) {
            String body = new String(in.readAllBytes(), StandardCharsets.UTF_8);
            assertThat(body).contains("\"openapi\"");
        }
    }

}
