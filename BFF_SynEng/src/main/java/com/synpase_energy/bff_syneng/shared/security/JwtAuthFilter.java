package com.synpase_energy.bff_syneng.shared.security;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.lang.NonNull;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.authentication.WebAuthenticationDetailsSource;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.Collections;

@Component
public class JwtAuthFilter extends OncePerRequestFilter {

    private final JwtUtil jwtUtil;

    public JwtAuthFilter(JwtUtil jwtUtil) {
        this.jwtUtil = jwtUtil;
    }

    @Override
    protected void doFilterInternal(
            @NonNull HttpServletRequest request,
            @NonNull HttpServletResponse response,
            @NonNull FilterChain filterChain
    ) throws ServletException, IOException {

        final String authHeader = request.getHeader("Authorization");
        final String jwt;
        final String username;

        // Se não tem header Authorization ou não começa com Bearer, segue a corrente (Spring Security bloqueará se a rota exigir auth)
        if (authHeader == null || !authHeader.startsWith("Bearer ")) {
            filterChain.doFilter(request, response);
            return;
        }

        jwt = authHeader.substring(7);

        try {
            username = jwtUtil.extractUsername(jwt);

            // Verifica se o usuário extraído não é nulo e se não há autenticação atual no contexto
            if (username != null && SecurityContextHolder.getContext().getAuthentication() == null) {
                
                // Valida o token e as claims
                if (jwtUtil.isTokenValid(jwt)) {
                    // Token válido, configura autenticação baseada em claims/roles do JWT se houver.
                    // Aqui definimos Collections.emptyList() porque é apenas verificação do JWT em si,
                    // mas pode ser modificado para extrair roles do `jwtUtil.extractAllClaims(jwt).get("roles")`.
                    UsernamePasswordAuthenticationToken authToken = new UsernamePasswordAuthenticationToken(
                            username,
                            null,
                            Collections.emptyList() // Aqui poderiam ir as authorities/roles do JWT
                    );
                    
                    authToken.setDetails(new WebAuthenticationDetailsSource().buildDetails(request));
                    SecurityContextHolder.getContext().setAuthentication(authToken);
                }
            }
        } catch (Exception e) {
            // Em caso de token malformado, expirado ou assinado incorretamente.
            logger.warn("JWT Evaluation Failed", e);
        }

        filterChain.doFilter(request, response);
    }
}
