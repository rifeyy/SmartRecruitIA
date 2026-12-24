package com.smartrecruit.security;

import com.smartrecruit.repository.UserRepository;
import jakarta.servlet.*;
import jakarta.servlet.http.*;
import java.io.IOException;
import java.util.*;
import lombok.RequiredArgsConstructor;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

@Component
@RequiredArgsConstructor
public class JwtAuthFilter extends OncePerRequestFilter {

  private final JwtService jwt;
  private final UserRepository users;

  protected void doFilterInternal(
    HttpServletRequest req,
    HttpServletResponse res,
    FilterChain chain
  ) throws ServletException, IOException {
    String header = req.getHeader("Authorization");
    if (header != null && header.startsWith("Bearer ")) try {
      var claims = jwt.parse(header.substring(7));
      users
        .findByEmail(claims.getSubject())
        .filter(
          u ->
            !u.isDisabled() &&
            u.isEmailVerified() &&
            Objects.equals(
              claims.getClaim("uid").asString(),
              u.getId().toString()
            ) &&
            Objects.equals(claims.getClaim("v").asInt(), u.getTokenVersion())
        )
        .ifPresent(u ->
          SecurityContextHolder.getContext().setAuthentication(
            new UsernamePasswordAuthenticationToken(
              u.getEmail(),
              null,
              List.of(new SimpleGrantedAuthority("ROLE_" + u.getRole().name()))
            )
          )
        );
    } catch (com.auth0.jwt.exceptions.JWTVerificationException | IllegalArgumentException e) {
      SecurityContextHolder.clearContext();
    }
    chain.doFilter(req, res);
  }
}
