package com.smartrecruit.security;

import com.auth0.jwt.JWT;
import com.auth0.jwt.JWTVerifier;
import com.auth0.jwt.algorithms.Algorithm;
import com.auth0.jwt.interfaces.DecodedJWT;
import com.smartrecruit.model.User;
import java.time.Instant;
import java.util.Base64;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

@Service
public class JwtService {
  private final Algorithm algorithm;
  private final JWTVerifier verifier;
  private final long expiration;

  public JwtService(
    @Value("${app.jwt.secret}") String secret,
    @Value("${app.jwt.expiration-ms:28800000}") long expiration
  ) {
    byte[] key = Base64.getDecoder().decode(secret.replace('-', '+').replace('_', '/'));
    if (key.length < 32 || expiration <= 0) {
      throw new IllegalArgumentException("Invalid session configuration");
    }
    // Match the key-size selection used by the previous signer.
    this.algorithm = key.length >= 64 ? Algorithm.HMAC512(key) :
      key.length >= 48 ? Algorithm.HMAC384(key) : Algorithm.HMAC256(key);
    this.verifier = JWT.require(algorithm)
      .withClaimPresence("sub")
      .withClaimPresence("uid")
      .withClaimPresence("v")
      .withClaimPresence("iat")
      .withClaimPresence("exp")
      .build();
    this.expiration = expiration;
  }

  public String generateToken(User user) {
    Instant now = Instant.now();
    return JWT.create()
      .withSubject(user.getEmail())
      .withClaim("uid", user.getId().toString())
      .withClaim("v", user.getTokenVersion())
      .withIssuedAt(now)
      .withExpiresAt(now.plusMillis(expiration))
      .sign(algorithm);
  }

  public DecodedJWT parse(String token) {
    if (token == null || token.length() > 4096 || token.chars().filter(c -> c == '.').count() != 2) {
      throw new IllegalArgumentException("Invalid session format");
    }
    DecodedJWT claims = verifier.verify(token);
    if (claims.getSubject() == null || claims.getExpiresAt() == null ||
        claims.getIssuedAt() == null || claims.getClaim("uid").asString() == null ||
        claims.getClaim("v").asInt() == null) {
      throw new IllegalArgumentException("Incomplete session");
    }
    return claims;
  }
}
