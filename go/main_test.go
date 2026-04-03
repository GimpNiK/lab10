package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/gin-gonic/gin"
)

func TestEchoHandler(t *testing.T) {
	gin.SetMode(gin.TestMode)
	hub := NewHub()
	router := setupRouter(hub)

	req := httptest.NewRequest(http.MethodGet, "/api/echo?msg=test123", nil)
	w := httptest.NewRecorder()
	router.ServeHTTP(w, req)

	if w.Code != http.StatusOK {
		t.Fatalf("expected status 200, got %d", w.Code)
	}

	var resp EchoResponse
	if err := json.Unmarshal(w.Body.Bytes(), &resp); err != nil {
		t.Fatalf("invalid JSON response: %v", err)
	}

	if resp.Echo != "test123" {
		t.Fatalf("expected echo='test123', got %q", resp.Echo)
	}
	if resp.Service != "gin" {
		t.Fatalf("expected service='gin', got %q", resp.Service)
	}
	if resp.Time == "" {
		t.Fatalf("expected non-empty time")
	}
}

func TestClientEmit_PushesToHubBroadcast(t *testing.T) {
	hub := NewHub()
	c := &Client{hub: hub}

	c.emit("user1", "hello")

	select {
	case raw := <-hub.broadcast:
		var out ChatMessageOut
		if err := json.Unmarshal(raw, &out); err != nil {
			t.Fatalf("invalid JSON broadcast payload: %v", err)
		}
		if out.User != "user1" || out.Message != "hello" {
			t.Fatalf("unexpected message: %#v", out)
		}
		if out.Service != "gin-ws" {
			t.Fatalf("expected service gin-ws, got %q", out.Service)
		}
		if out.Time == "" {
			t.Fatalf("expected non-empty time")
		}
	case <-time.After(1 * time.Second):
		t.Fatalf("did not receive broadcast payload")
	}
}

