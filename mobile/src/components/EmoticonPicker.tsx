import React from "react";
import {
  FlatList,
  Image,
  Pressable,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { emoticons, type Emoticon } from "../config/emoticons";
import { Ionicons } from "@expo/vector-icons";

interface EmoticonPickerProps {
  onSelect: (emoticon: Emoticon) => void;
  onClose?: () => void;
  visible?: boolean;
}

export function EmoticonPicker({
  onSelect,
  onClose,
  visible = true,
}: EmoticonPickerProps) {
  if (!visible) return null;

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <View style={styles.titleRow}>
          <Text style={styles.title}>다람쥐 토리의 이모티콘</Text>
          <Text style={styles.subtitle}>터치하면 바로 전송돼요</Text>
        </View>
        {onClose && (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="이모티콘 창 닫기"
            onPress={onClose}
            hitSlop={8}
            style={styles.closeBtn}
          >
            <Ionicons name="close-circle" size={22} color="#756E63" />
          </Pressable>
        )}
      </View>
      <FlatList
        data={emoticons}
        keyExtractor={(item) => item.id}
        numColumns={4}
        showsVerticalScrollIndicator={true}
        contentContainerStyle={styles.listContent}
        keyboardShouldPersistTaps="handled"
        renderItem={({ item }) => (
          <Pressable
            style={({ pressed }) => [
              styles.item,
              pressed && styles.itemPressed,
            ]}
            onPress={() => onSelect(item)}
            accessibilityRole="button"
            accessibilityLabel={`이모티콘 ${item.name}`}
          >
            <Image
              source={item.source}
              style={styles.emoticonImage}
              resizeMode="contain"
            />
            <Text style={styles.name} numberOfLines={1}>
              {item.name}
            </Text>
          </Pressable>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    height: 270,
    backgroundColor: "#FBF9F3FA",
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    borderTopWidth: 1,
    borderColor: "#E5E1D5",
    shadowColor: "#000",
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.1,
    shadowRadius: 5,
    elevation: 6,
    paddingBottom: 6,
  },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: "#E2DDD0",
  },
  titleRow: {
    flexDirection: "row",
    alignItems: "baseline",
    gap: 8,
  },
  title: {
    fontSize: 14,
    fontWeight: "700",
    color: "#423C33",
  },
  subtitle: {
    fontSize: 11,
    color: "#8B8274",
  },
  closeBtn: {
    padding: 2,
  },
  listContent: {
    paddingHorizontal: 8,
    paddingTop: 8,
    paddingBottom: 16,
  },
  item: {
    flex: 1 / 4,
    alignItems: "center",
    justifyContent: "center",
    paddingVertical: 8,
    paddingHorizontal: 4,
    borderRadius: 12,
    marginVertical: 2,
  },
  itemPressed: {
    backgroundColor: "#EAE5D588",
    transform: [{ scale: 0.95 }],
  },
  emoticonImage: {
    width: 60,
    height: 60,
  },
  name: {
    marginTop: 4,
    fontSize: 11,
    color: "#5C5446",
    textAlign: "center",
  },
});
