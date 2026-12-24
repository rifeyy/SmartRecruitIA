package com.smartrecruit;

import static org.junit.jupiter.api.Assertions.*;

import com.auth0.jwt.exceptions.JWTVerificationException;
import com.smartrecruit.model.User;
import com.smartrecruit.security.JwtService;
import java.security.SecureRandom;
import java.util.Base64;
import org.junit.jupiter.api.Test;

class JwtServiceTests {
  private JwtService service(int size) {
    var key = new byte[size];
    new SecureRandom().nextBytes(key);
    return new JwtService(Base64.getUrlEncoder().encodeToString(key), 60000);
  }

  @Test
  void roundTripForEachSupportedKeyLength() {
    var user = User.builder().email("test@example.test").id(23L).tokenVersion(4).build();
    for (int size : new int[] {32, 48, 64}) {
      var jwt = service(size);
      var token = jwt.generateToken(user);
      var claims = jwt.parse(token);
      assertEquals(user.getEmail(), claims.getSubject());
      assertEquals("23", claims.getClaim("uid").asString());
      assertEquals(4, claims.getClaim("v").asInt());
      assertThrows(JWTVerificationException.class, () -> service(size).parse(token));
    }
  }

  @Test
  void rejectsInvalidConfigurationAndUnsupportedFormats() {
    assertThrows(IllegalArgumentException.class, () -> service(16));
    var jwt = service(64);
    assertThrows(IllegalArgumentException.class, () -> jwt.parse("a.b.c.d.e"));
    assertThrows(IllegalArgumentException.class, () -> jwt.parse("a.b." + "c".repeat(4096)));
  }
}
