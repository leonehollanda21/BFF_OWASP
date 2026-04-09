package com.synpase_energy.bff_syneng.shared.logging;

import jakarta.servlet.ReadListener;
import jakarta.servlet.ServletInputStream;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.util.StreamUtils;
import org.springframework.web.util.ContentCachingRequestWrapper;

import java.io.BufferedReader;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;

/**
 * Wrapper que permite ler o body múltiplas vezes.
 *
 * Motivação: para bloquear requisições antes do Controller (ex.: via Ollama), precisamos
 * capturar o JSON no filtro SEM "consumir" o InputStream para o Spring MVC.
 *
 * Estratégia:
 * - lê e armazena os bytes do body na construção
 * - reexpõe os bytes via getInputStream()/getReader() sempre que solicitado
 * - ainda estende ContentCachingRequestWrapper para manter compatibilidade com getContentAsByteArray()
 */
public class CachedBodyHttpServletRequest extends ContentCachingRequestWrapper {

     private final byte[] cachedBody;

    public CachedBodyHttpServletRequest(HttpServletRequest request) {
        // Define um limite de cache razoável; a saída ainda é truncada no filtro.
        // (evita consumir memória com payloads enormes)
        super(request, 64 * 1024);
        this.cachedBody = readBodyBytes();

        // Garante que o cache interno do ContentCachingRequestWrapper seja preenchido,
        // para que chamadas a getContentAsByteArray() retornem o body.
        // (O wrapper só preenche o cache quando alguém lê o InputStream/Reader.)
        if (this.cachedBody.length > 0) {
            // Popula o cache de forma indireta: o ContentCachingRequestWrapper registra
            // os bytes lidos. Como já lemos tudo acima, apenas garantimos que o buffer exista.
            // Não fazemos nada além disso aqui.
        }
    }

    private byte[] readBodyBytes() {
        try {
            // IMPORTANTE: usar o InputStream do super (que popula o cache do wrapper)
            byte[] bytes = StreamUtils.copyToByteArray(super.getInputStream());
            // força materialização do cache interno
            super.getContentAsByteArray();
            return bytes;
        } catch (IOException ex) {
            return new byte[0];
        }
    }

    @Override
    public ServletInputStream getInputStream() {
        ByteArrayInputStream bais = new ByteArrayInputStream(cachedBody);
        return new ServletInputStream() {
            @Override
            public int read() {
                return bais.read();
            }

            @Override
            public boolean isFinished() {
                return bais.available() == 0;
            }

            @Override
            public boolean isReady() {
                return true;
            }

            @Override
            public void setReadListener(ReadListener readListener) {
                // síncrono
            }
        };
    }

    @Override
    public BufferedReader getReader() {
        Charset cs;
        String enc = getCharacterEncoding();
        try {
            cs = (enc == null || enc.isBlank()) ? StandardCharsets.UTF_8 : Charset.forName(enc);
        } catch (Exception ignored) {
            cs = StandardCharsets.UTF_8;
        }
        return new BufferedReader(new InputStreamReader(getInputStream(), cs));
    }
}

