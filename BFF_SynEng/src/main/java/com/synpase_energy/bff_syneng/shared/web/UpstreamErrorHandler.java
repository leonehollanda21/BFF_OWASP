package com.synpase_energy.bff_syneng.shared.web;

import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.client.HttpStatusCodeException;

/**
 * Repassa erros do backend upstream (FastAPI/Python) sem mascarar em 500.
 *
 * Ex.: se o Python responder 401/403/422 com um body JSON, o BFF devolve o mesmo status e body.
 */
@RestControllerAdvice
public class UpstreamErrorHandler {

    @ExceptionHandler(HttpStatusCodeException.class)
    public ResponseEntity<String> handleHttpStatusCodeException(HttpStatusCodeException ex) {
        HttpHeaders headers = new HttpHeaders();
        // preserva content-type se vier do upstream
        if (ex.getResponseHeaders() != null && ex.getResponseHeaders().getContentType() != null) {
            headers.setContentType(ex.getResponseHeaders().getContentType());
        }
        return new ResponseEntity<>(ex.getResponseBodyAsString(), headers, ex.getStatusCode());
    }
}

