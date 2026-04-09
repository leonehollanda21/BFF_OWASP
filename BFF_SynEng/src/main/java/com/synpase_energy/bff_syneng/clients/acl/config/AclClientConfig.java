package com.synpase_energy.bff_syneng.clients.acl.config;

import com.synpase_energy.bff_syneng.clients.acl.AclPythonClient;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.client.RestClient;
import org.springframework.http.client.JdkClientHttpRequestFactory;

import java.net.http.HttpClient;
import java.time.Duration;

@Configuration
public class AclClientConfig {

    @Bean
    public RestClient aclRestClient(@Value("${clients.fastapi.base-url:http://localhost:8000}") String baseUrl) {
        // Usa JDK HttpClient e força HTTP/1.1 para evitar tentativas de upgrade/h2c.
        HttpClient httpClient = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .connectTimeout(Duration.ofSeconds(10))
                .build();

        return RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(new JdkClientHttpRequestFactory(httpClient))
                .build();
    }

    @Bean
    public AclPythonClient aclPythonClient(RestClient aclRestClient) {
        return new AclPythonClient(aclRestClient);
    }
}

