package com.synpase_energy.bff_syneng.clients.contracts.config;

import com.synpase_energy.bff_syneng.clients.contracts.ContractsPythonClient;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

import java.net.http.HttpClient;
import java.time.Duration;

@Configuration
public class ContractsClientConfig {

    @Bean
    public RestClient contractsRestClient(
            @Value("${clients.fastapi.base-url:http://localhost:8000}") String baseUrl
    ) {
        HttpClient httpClient = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .connectTimeout(Duration.ofSeconds(5))
                .build();

        return RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(new JdkClientHttpRequestFactory(httpClient))
                .build();
    }

    @Bean
    public ContractsPythonClient contractsPythonClient(RestClient contractsRestClient) {
        return new ContractsPythonClient(contractsRestClient);
    }
}

