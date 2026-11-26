import React from "react";
import { Image, StyleSheet, Text, View } from "react-native";
import { type Emoticon } from "../config/emoticons";

interface EmoticonViewProps {
  emoticon: Emoticon;
  isUser?: boolean;
}

export function EmoticonView({ emoticon, isUser = true }: EmoticonViewProps) {
  return (
    <View style={styles.container}>
      <Image
        source={emoticon.source}
        style={styles.image}
        resizeMode="contain"
        accessibilityLabel={`이모티콘: ${emoticon.name}`}
      />
      <Text style={[styles.label, isUser ? styles.userLabel : styles.assistantLabel]}>
        {emoticon.name}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    alignItems: "center",
    justifyContent: "center",
    paddingVertical: 4,
    paddingHorizontal: 6,
  },
  image: {
    width: 108,
    height: 108,
  },
  label: {
    marginTop: 4,
    fontSize: 12,
    fontWeight: "600",
  },
  userLabel: {
    color: "#4B5643",
  },
  assistantLabel: {
    color: "#5C5446",
  },
});
