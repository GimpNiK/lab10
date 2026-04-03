package main

import (
	_ "embed"
	"encoding/json"
	"net/http"
	"os"
	"time"

	"github.com/gin-gonic/gin"
	"github.com/gorilla/websocket"
)

//go:embed openapi.json
var openapiSpec []byte

type EchoResponse struct {
	Echo    string `json:"echo"`
	Service string `json:"service"`
	Time    string `json:"time"`
}

func main() {
	port := os.Getenv("PORT")
	if port == "" {
		port = "8081"
	}

	router := gin.New()
	hub := NewHub()
	go hub.Run()
	router = setupRouter(hub)

	if err := router.Run(":" + port); err != nil {
		panic(err)
	}
}

func setupRouter(hub *Hub) *gin.Engine {
	router := gin.New()
	router.Use(gin.Recovery())

	router.GET("/health", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"status": "ok"})
	})

	router.GET("/api/echo", func(c *gin.Context) {
		msg := c.Query("msg")
		if msg == "" {
			msg = "hello"
		}

		c.JSON(http.StatusOK, EchoResponse{
			Echo:    msg,
			Service: "gin",
			Time:    time.Now().UTC().Format(time.RFC3339Nano),
		})
	})

	// Serve static OpenAPI spec for the Gin endpoints.
	router.GET("/openapi.json", func(c *gin.Context) {
		c.Data(http.StatusOK, "application/json; charset=utf-8", openapiSpec)
	})

	router.GET("/ws", func(c *gin.Context) {
		serveWS(hub, c.Writer, c.Request)
	})

	return router
}

// ---------------- WebSocket chat ----------------

type ChatMessage struct {
	User    string `json:"user"`
	Message string `json:"message"`
}

type ChatMessageOut struct {
	User    string `json:"user"`
	Message string `json:"message"`
	Time    string `json:"time"`
	Service string `json:"service"`
}

type Client struct {
	conn *websocket.Conn
	send chan []byte
	hub  *Hub
}

type Hub struct {
	clients    map[*Client]bool
	register   chan *Client
	unregister chan *Client
	broadcast  chan []byte
}

func NewHub() *Hub {
	return &Hub{
		clients:    make(map[*Client]bool),
		register:   make(chan *Client),
		unregister: make(chan *Client),
		broadcast:  make(chan []byte, 1024),
	}
}

func (h *Hub) Run() {
	for {
		select {
		case client := <-h.register:
			h.clients[client] = true
		case client := <-h.unregister:
			if _, ok := h.clients[client]; ok {
				delete(h.clients, client)
				close(client.send)
			}
		case msg := <-h.broadcast:
			for client := range h.clients {
				select {
				case client.send <- msg:
				default:
					// If the client is slow, drop the message to avoid blocking the hub.
				}
			}
		}
	}
}

var upgrader = websocket.Upgrader{
	ReadBufferSize:  1024,
	WriteBufferSize: 1024,
	CheckOrigin: func(r *http.Request) bool {
		// Lab/demo mode: allow all origins.
		return true
	},
}

func serveWS(hub *Hub, w http.ResponseWriter, r *http.Request) {
	conn, err := upgrader.Upgrade(w, r, nil)
	if err != nil {
		return
	}

	client := &Client{
		conn: conn,
		send: make(chan []byte, 256),
		hub:  hub,
	}
	hub.register <- client

	go client.writePump()
	client.readPump()
}

func (c *Client) readPump() {
	defer func() {
		c.hub.unregister <- c
		_ = c.conn.Close()
	}()

	_ = c.conn.SetReadDeadline(time.Now().Add(60 * time.Second))
	c.conn.SetReadLimit(1024 * 64)

	for {
		_, payload, err := c.conn.ReadMessage()
		if err != nil {
			return
		}

		// Accept either JSON payload or plain text.
		var in ChatMessage
		if err := json.Unmarshal(payload, &in); err == nil && in.Message != "" {
			c.emit(in.User, in.Message)
			continue
		}

		// Fallback: treat payload as message text.
		c.emit("anon", string(payload))
	}
}

func (c *Client) emit(user, message string) {
	out := ChatMessageOut{
		User:    user,
		Message: message,
		Time:    time.Now().UTC().Format(time.RFC3339Nano),
		Service: "gin-ws",
	}
	data, _ := json.Marshal(out)
	c.hub.broadcast <- data
}

func (c *Client) writePump() {
	defer func() {
		_ = c.conn.Close()
	}()

	for msg := range c.send {
		if err := c.conn.WriteMessage(websocket.TextMessage, msg); err != nil {
			return
		}
	}
}

